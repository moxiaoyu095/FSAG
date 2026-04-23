import { createSlice, PayloadAction } from "@reduxjs/toolkit";
import type { VoteResponse } from "../types";

interface VoteState { data: VoteResponse | null; }
const initialState: VoteState = { data: null };

const voteSlice = createSlice({
  name: "vote",
  initialState,
  reducers: {
    setVoteData(state, action: PayloadAction<VoteResponse>) { state.data = action.payload; },
  },
});

export const { setVoteData } = voteSlice.actions;
export default voteSlice.reducer;