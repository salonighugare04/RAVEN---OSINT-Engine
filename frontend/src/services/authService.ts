import { authAxiosInstance } from './api'

const AUTH_BASE = import.meta.env.VITE_AUTH_URL || 'http://localhost:8000'

export const authService = {
    // 1. SIGNUP
    signup: async (username: string, email: string, password: string, fullName: string) => {
        const response = await authAxiosInstance.post('/auth/signup', {
            username,
            email,
            password,
            full_name: fullName,
        })
        return response.data
    },

    // 2. VERIFY OTP
    verifyOTP: async (email: string, otpCode: string) => {
        const response = await authAxiosInstance.post('/auth/verify-otp', {
            email,
            otp_code: otpCode,
        })
        if (response.data.access_token) {
            localStorage.setItem('auth_token', response.data.access_token)
            localStorage.setItem('user', JSON.stringify(response.data.user))
        }
        return response.data
    },

    // 3. LOGIN
    login: async (username: string, password: string) => {
        const response = await authAxiosInstance.post('/auth/login', {
            username,
            password,
        })
        if (response.data.access_token) {
            localStorage.setItem('auth_token', response.data.access_token)
            localStorage.setItem('user', JSON.stringify(response.data.user))
        }
        return response.data
    },

    // 4. GET CURRENT USER
    getCurrentUser: async () => {
        const response = await authAxiosInstance.get('/auth/me')
        return response.data
    },

    // 5. LOGOUT
    logout: async () => {
        await authAxiosInstance.post('/auth/logout')
        localStorage.removeItem('auth_token')
        localStorage.removeItem('user')
    },

    // 6. RESEND OTP
    resendOTP: async (email: string) => {
        const response = await authAxiosInstance.post(`/auth/resend-otp?email=${email}`)
        return response.data
    },

    // OAUTH - Direct Redirect to Backend
    initiateGitHubLogin: (redirectUrl?: string) => {
        const url = new URL(`${AUTH_BASE}/auth/github/login`)
        if (redirectUrl) {
            url.searchParams.append('redirect_url', redirectUrl)
        }
        window.location.href = url.toString()
    },

    initiateGoogleLogin: (redirectUrl?: string) => {
        const url = new URL(`${AUTH_BASE}/auth/google/login`)
        if (redirectUrl) {
            url.searchParams.append('redirect_url', redirectUrl)
        }
        window.location.href = url.toString()
    },

    // Handle OAuth Callback (extract token from URL)
    handleOAuthCallback: () => {
        const params = new URLSearchParams(window.location.search)
        const token = params.get('token')
        const error = params.get('error')

        if (error) {
            console.error('OAuth error:', error)
            return { success: false, error }
        }

        if (token) {
            localStorage.setItem('auth_token', token)
            // Clean up URL
            window.history.replaceState({}, document.title, window.location.pathname)
            return { success: true, token }
        }

        return { success: false }
    },
}