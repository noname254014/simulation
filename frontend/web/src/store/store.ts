import { configureStore } from "@reduxjs/toolkit";
import { api } from "../api/api";
import scenarioDraftReducer from "./scenarioDraftSlice";

export const store = configureStore({
  reducer: {
    [api.reducerPath]: api.reducer,
    scenarioDraft: scenarioDraftReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(api.middleware),
});

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
