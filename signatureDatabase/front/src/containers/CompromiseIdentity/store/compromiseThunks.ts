import { createAsyncThunk } from "@reduxjs/toolkit";
import type {
  GlobalError,
  BlackListCompromiseData,
  ListQuery,
} from "../../../types";
import axiosApi from "../../../axiosApi";
import { isAxiosError } from "axios";

// Эндпоинт защищён JWT — токен подставляет интерсептор axiosApi
export const getCompromises = createAsyncThunk<
  BlackListCompromiseData,
  ListQuery,
  { rejectValue: GlobalError }
>(
  "compromises/getCompromises",
  async ({ search, limit, offset }, { rejectWithValue }) => {
    try {
      const res = await axiosApi.get<BlackListCompromiseData>(
        "/api/cti/threat-list",
        { params: { search: search || undefined, limit, offset } },
      );
      return res.data;
    } catch (e) {
      if (isAxiosError(e) && e.response && e.response.status === 400) {
        return rejectWithValue(e.response.data);
      }
      throw e;
    }
  },
);
