import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
  /** Optional label shown before the error message (e.g. "SummaryCard"). */
  name?: string;
}

interface State {
  error: Error | null;
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error(`[ErrorBoundary${this.props.name ? ` – ${this.props.name}` : ""}]`, error, info.componentStack);
  }

  private reset = () => this.setState({ error: null });

  render() {
    if (this.state.error) {
      return (
        <div
          style={{
            borderRadius: 18,
            border: "1px solid rgba(255,126,107,0.32)",
            background: "rgba(255,126,107,0.10)",
            padding: "20px 24px",
            color: "var(--red, #ff7e6b)",
            lineHeight: 1.7,
          }}
        >
          <div style={{ fontWeight: 700, marginBottom: 6 }}>
            哎呀，出错了{this.props.name ? `（${this.props.name}）` : ""}
          </div>
          <div style={{ fontSize: 13, color: "var(--muted, #91a7b7)", wordBreak: "break-word" }}>
            {this.state.error.message}
          </div>
          <button
            onClick={this.reset}
            style={{
              marginTop: 12,
              border: "1px solid rgba(255,126,107,0.35)",
              borderRadius: 999,
              background: "transparent",
              color: "var(--red, #ff7e6b)",
              padding: "6px 16px",
              cursor: "pointer",
              fontSize: 13,
            }}
          >
            重试
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
