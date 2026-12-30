import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token");

    if (token) {
      config.headers.set("Authorization", `Bearer ${token}`);
    }

    return config;
  },
  (error) => Promise.reject(error),
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,

  (error) => {
    const status = error.response?.status;
    const requestUrl = error.config?.url;

    const isAuthRequest = requestUrl === "/login" || requestUrl === "/register";

    const currentToken = localStorage.getItem("access_token");

    const requestToken =
      error.config?.headers?.get?.("Authorization") ??
      error.config?.headers?.Authorization;

    if (
      status === 401 &&
      !isAuthRequest &&
      currentToken &&
      requestToken === `Bearer ${currentToken}`
    ) {
      localStorage.removeItem("access_token");

      window.dispatchEvent(new Event("auth:expired"));

      window.location.replace("/login");
    }

    return Promise.reject(error);
  },
);

export default api;
