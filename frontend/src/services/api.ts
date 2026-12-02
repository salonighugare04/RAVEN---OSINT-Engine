import axios, { AxiosInstance } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
const AUTH_BASE_URL = import.meta.env.VITE_AUTH_URL || 'http://localhost:8000';

// Main API instance (for /api/v1/* routes)
const axiosInstance: AxiosInstance = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Auth API instance (for /auth/* routes — no /api/v1 prefix)
const authAxiosInstance: AxiosInstance = axios.create({
    baseURL: AUTH_BASE_URL,
    timeout: 30000,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Add interceptors to both instances
const addInterceptors = (instance: AxiosInstance) => {
    // Request interceptor - add JWT token
    instance.interceptors.request.use(
        (config) => {
            const token = localStorage.getItem('auth_token')
            if (token) {
                config.headers.Authorization = `Bearer ${token}`
            }
            return config
        },
        (error) => Promise.reject(error)
    )

    // Response interceptor - handle errors
    instance.interceptors.response.use(
        (response) => response,
        (error) => {
            if (error.response?.status === 401) {
                localStorage.removeItem('auth_token')
                window.location.href = '/login'
            }
            return Promise.reject(error)
        }
    )
}

addInterceptors(axiosInstance)
addInterceptors(authAxiosInstance)

export { authAxiosInstance }
export default axiosInstance