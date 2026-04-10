import { createSlice, PayloadAction } from "@reduxjs/toolkit";

interface VoteState { data: Record<string, unknown> | null; }
const initialState: VoteState = { data: null };

const voteSlice = createSlice({
  name: "vote",
  initialState,
  reducers: {
    setVoteData(state, action: PayloadAction<Record<string, unknown>>) { state.data = action.payload; },
  },
});

export const { setVoteData } = voteSlice.actions;
export default voteSlice.reducer;