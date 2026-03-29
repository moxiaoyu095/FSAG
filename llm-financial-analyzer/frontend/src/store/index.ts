import { configureStore } from "@reduxjs/toolkit";
import analysisReducer from "./analysisSlice";
import voteReducer from "./voteSlice";

export const store = configureStore({
  reducer: {
    analysis: analysisReducer,
    vote: voteReducer,
  },
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;