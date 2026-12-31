import axios from 'axios';

function resolveApiBaseUrl() {
    if (import.meta.env.VITE_API_BASE_URL) {
        return import.meta.env.VITE_API_BASE_URL;
    }

    if (typeof window !== 'undefined') {
        const protocol = window.location.protocol || 'http:';
        const hostname = window.location.hostname || 'localhost';
        const backendPort = import.meta.env.VITE_API_PORT || '5000';
        return `${protocol}//${hostname}:${backendPort}/api`;
    }

    return 'http://localhost:5000/api';
}

const apiBaseUrl = resolveApiBaseUrl();
const csrfStorageKey = `csrf_token:${apiBaseUrl}`;
let csrfBootstrapPromise = null;

const api = axios.create({
    baseURL: apiBaseUrl,
    withCredentials: true,
});

export const getResponseData = (response) => response?.data?.data ?? {};

export const getResponseMeta = (response) => response?.data?.meta ?? {};

export const getErrorData = (error) => error?.response?.data?.data ?? null;

export const getErrorMessage = (error, fallback = 'Request failed') =>
    error?.response?.data?.error?.message || error?.message || fallback;

export const getErrorDetails = (error) => error?.response?.data?.error?.details;

export const getStoredCsrfToken = () => {
    if (typeof window === 'undefined') {
        return null;
    }
    return sessionStorage.getItem(csrfStorageKey);
};

export const setStoredCsrfToken = (token) => {
    if (typeof window === 'undefined') {
        return;
    }
    if (!token) {
        sessionStorage.removeItem(csrfStorageKey);
        return;
    }
    sessionStorage.setItem(csrfStorageKey, token);
};

function isMutatingMethod(method) {
    return ['post', 'put', 'patch', 'delete'].includes(String(method || '').toLowerCase());
}

function isCsrfBootstrapRequest(config) {
    return String(config?.url || '').includes('/auth/get_token');
}

async function ensureCsrfToken(forceRefresh = false) {
    if (!forceRefresh) {
        const existingToken = getStoredCsrfToken();
        if (existingToken) {
            return existingToken;
        }
    }

    if (!csrfBootstrapPromise) {
        csrfBootstrapPromise = (async () => {
            const res = await api.get('/auth/get_token');
            const data = getResponseData(res);
            if (data.csrf_token) {
                setStoredCsrfToken(data.csrf_token);
                return data.csrf_token;
            }
            return '';
        })().finally(() => {
            csrfBootstrapPromise = null;
        });
    }

    return csrfBootstrapPromise;
}

export const fetchCsrfToken = async () => {
    try {
        await ensureCsrfToken(true);
    } catch (error) {
        console.error('Failed to fetch pre-flight token', error);
    }
};

api.interceptors.request.use(async (config) => {
    if (!isMutatingMethod(config.method) || isCsrfBootstrapRequest(config)) {
        return config;
    }

    let token = getStoredCsrfToken();
    if (!token) {
        token = await ensureCsrfToken();
    }

    if (token) {
        config.headers = config.headers || {};
        config.headers['X-CSRF-Token'] = token;
    }

    return config;
});

api.interceptors.response.use(
    (response) => response,
    async (error) => {
        const requestConfig = error?.config || {};
        const errorCode = error?.response?.data?.error?.code;
        const rotatedToken = getErrorData(error)?.new_csrf_token;

        if (rotatedToken) {
            setStoredCsrfToken(rotatedToken);
        }

        if (
            errorCode === 'invalid_csrf_token'
            && isMutatingMethod(requestConfig.method)
            && !requestConfig._csrfRetried
            && !isCsrfBootstrapRequest(requestConfig)
        ) {
            requestConfig._csrfRetried = true;
            const refreshedToken = await ensureCsrfToken(true);
            if (refreshedToken) {
                requestConfig.headers = requestConfig.headers || {};
                requestConfig.headers['X-CSRF-Token'] = refreshedToken;
                return api(requestConfig);
            }
        }

        return Promise.reject(error);
    }
);

export default api;
