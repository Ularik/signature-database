import { createAsyncThunk } from "@reduxjs/toolkit";
import type { GlobalError, BlackListIpData, ListQuery } from "../../../types";
import axiosApi from "../../../axiosApi";
import { isAxiosError } from "axios";

export const getIpList = createAsyncThunk<
  BlackListIpData,
  ListQuery,
  { rejectValue: GlobalError }
>("ip/getIpList", async ({ search, limit, offset }, { rejectWithValue }) => {
  try {
    const res = await axiosApi.get<BlackListIpData>("/api/cti/black-list-ip", {
      // undefined-параметры axios не отправляет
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
