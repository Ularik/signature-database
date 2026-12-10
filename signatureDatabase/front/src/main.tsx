import { createRoot } from 'react-dom/client';
import './index.css';
import App from './App.tsx';
import { BrowserRouter } from "react-router";
import CssBaseline from "@mui/material/CssBaseline";
import { store, persistor } from "./app/store.ts";
import { PersistGate } from "redux-persist/integration/react";
import { Provider } from "react-redux";
import { ToastContainer } from "react-toastify";
import { addInterceptors } from "./axiosApi.ts";

// Подставляет JWT из стора в заголовок Authorization каждого запроса
addInterceptors(store);

createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <CssBaseline />
    <PersistGate persistor={persistor}>
      <Provider store={store}>
        <App />
      </Provider>
      <ToastContainer/>
    </PersistGate>
  </BrowserRouter>,
);
