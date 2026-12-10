import { createAsyncThunk } from "@reduxjs/toolkit";
import type { GlobalError, BlackListUrlData, ListQuery } from "../../../types";
import axiosApi from "../../../axiosApi";
import { isAxiosError } from "axios";

export const getUrlList = createAsyncThunk<
  BlackListUrlData,
  ListQuery,
  { rejectValue: GlobalError }
>("url/getUrlList", async ({ search, limit, offset }, { rejectWithValue }) => {
  try {
    const res = await axiosApi.get<BlackListUrlData>("/api/cti/black-list-url", {
      params: { search: search || undefined, limit, offset },
    });
    return res.data;
  } catch (e) {
    if (isAxiosError(e) && e.response && e.response.status === 400) {
      return rejectWithValue(e.response.data);
    }
    throw e;
  }
});
