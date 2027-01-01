import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
});

let handleSessionExpired = () => {};

// App registers a callback here so that an expired session returns the user
// to the login page without reloading the browser.
export function onSessionExpired(callback) {
    handleSessionExpired = callback;
}

api.interceptors.request.use((config) => {
    const token = localStorage.getItem("access_token");
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

api.interceptors.response.use(
    (response) => response,
    (error) => {
        // A failed login is also a 401, but there is no session to end.
        const hadSession = Boolean(error.config?.headers?.Authorization);

        if (error.response?.status === 401 && hadSession) {
            handleSessionExpired();
        }

        return Promise.reject(error);
    }
);

export function getErrorMessage(error) {
    if (!error.response) {
        return "Unable to reach the server. Please try again.";
    }

    const detail = error.response.data?.detail;

    if (typeof detail === "string") {
        return detail;
    }

    if (Array.isArray(detail) && detail.length > 0) {
        const field = String(detail[0].loc?.at(-1) ?? "").replaceAll("_", " ");
        return field ? `${field}: ${detail[0].msg}` : detail[0].msg;
    }

    return "Something went wrong. Please try again.";
}

export default api;
