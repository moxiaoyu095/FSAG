import { useCallback, useEffect, useRef, useState } from "react";
import { buildSummaryPayload, streamExplanation } from "../api/analysisApi";
import type { SSEEvent, SymbolAnalysis } from "../types";

export interface StreamingState {
  /** Accumulated text so far */
  text: string;
  /** Whether the stream is currently active */
  streaming: boolean;
  /** Whether the stream completed successfully */
  done: boolean;
  /** Error message if the stream failed */
  error: string | null;
}

const INITIAL: StreamingState = { text: "", streaming: false, done: false, error: null };

/**
 * Hook that streams the Qwen LLM explanation for the given analysis data.
 *
 * Features:
 *  - Uses requestAnimationFrame batching to prevent UI jitter
 *  - Aborts in-flight streams on unmount or re-trigger
 *  - Handles network errors and partial interruptions
 */
export function useStreamingText(analysisData: SymbolAnalysis | null) {
  const [state, setState] = useState<StreamingState>(INITIAL);

  // Accumulate tokens in refs and flush via rAF to avoid per-token re-renders
  const textRef = useRef("");
  const rafRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const flushToState = useCallback(() => {
    setState((prev) => (prev.text === textRef.current ? prev : { ...prev, text: textRef.current }));
    rafRef.current = 0;
  }, []);

  const scheduleFlush = useCallback(() => {
    if (!rafRef.current) {
      rafRef.current = requestAnimationFrame(flushToState);
    }
  }, [flushToState]);

  /** Cancel any in-flight stream */
  const abort = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = 0;
    }
  }, []);

  /** Start streaming for the current analysis data */
  const start = useCallback(() => {
    if (!analysisData) return;

    // Abort previous stream
    abort();

    // Reset state
    textRef.current = "";
    setState({ text: "", streaming: true, done: false, error: null });

    const payload = buildSummaryPayload(analysisData);

    const controller = streamExplanation(
      payload,
      (event: SSEEvent) => {
        switch (event.type) {
          case "token":
            textRef.current += event.content;
            scheduleFlush();
            break;
          case "done":
            // Final flush with complete text
            textRef.current = event.content || textRef.current;
            if (rafRef.current) {
              cancelAnimationFrame(rafRef.current);
              rafRef.current = 0;
            }
            setState({ text: textRef.current, streaming: false, done: true, error: null });
            break;
          case "error":
            if (rafRef.current) {
              cancelAnimationFrame(rafRef.current);
              rafRef.current = 0;
            }
            setState((prev) => ({
              ...prev,
              streaming: false,
              done: false,
              error: event.content || "Stream error",
            }));
            break;
        }
      },
      (err: Error) => {
        setState((prev) => ({
          ...prev,
          streaming: false,
          done: false,
          error: err.message || "Connection lost",
        }));
      },
    );

    abortRef.current = controller;
  }, [analysisData, abort, scheduleFlush]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      abort();
    };
  }, [abort]);

  return {
    ...state,
    start,
    abort,
  };
}
