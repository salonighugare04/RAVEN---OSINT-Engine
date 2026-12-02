import axiosInstance from './api'

export const searchService = {
    createSearch: async (searchParams: {
        full_name?: string
        username?: string
        email?: string
        phone?: string
        search_mode?: 'fast' | 'balanced' | 'deep'
    }) => {
        const response = await axiosInstance.post('/search', {
            username: searchParams.username,
            email: searchParams.email,
            phone: searchParams.phone,
            full_name: searchParams.full_name,
            search_mode: searchParams.search_mode || 'balanced',
            timeout: 120,
            max_parallel: 4,
        })
        return response.data
    },

    getProgress: async (searchId: string) => {
        try {
            const response = await axiosInstance.get(`/search/${searchId}/progress`)
            return response.data
        } catch (error: any) {
            if (error.response?.status === 202) {
                return { status: 'processing' }
            }
            throw error
        }
    },

    getResults: async (searchId: string) => {
        try {
            const response = await axiosInstance.get(`/search/${searchId}/results`)
            return response.data
        } catch (error: any) {
            if (error.response?.status === 202) {
                return { status: 'processing' }
            }
            throw error
        }
    },

    // ✅ IMPROVED: Works for both active and archived reports
    getVisualization: async (searchId: string) => {
        try {
            console.log(`[searchService] 🔍 Fetching visualization: ${searchId}`)
            const response = await axiosInstance.get(`/downloads/${searchId}/visualization`)
            console.log(`[searchService] ✅ Visualization loaded`)
            return response.data
        } catch (error: any) {
            console.error(`[searchService] ❌ Visualization error:`, error.response?.status, error.message)

            const status = error.response?.status
            let errorMsg = 'Failed to load visualization'

            if (status === 404) {
                errorMsg = `Report not found. Try refreshing the reports list.`
            } else if (status === 202) {
                errorMsg = `Report is still being processed. Please try again shortly.`
            } else if (status === 403) {
                errorMsg = `You don't have permission to view this report.`
            } else if (status === 500) {
                errorMsg = `Server error loading report. Please try again.`
            }

            throw new Error(errorMsg)
        }
    },

    downloadPDF: async (searchId: string) => {
        try {
            const response = await axiosInstance.get(`/downloads/${searchId}/pdf`, {
                responseType: 'blob',
            })
            return response.data
        } catch (error: any) {
            const status = error.response?.status
            if (status === 501) {
                throw new Error('PDF reports are not currently available.')
            }
            throw error
        }
    },

    downloadJSON: async (searchId: string) => {
        const response = await axiosInstance.get(`/downloads/${searchId}/visualization`)
        return response.data
    },

    downloadBatch: async (batchId: string) => {
        const response = await axiosInstance.get(`/downloads/batch/${batchId}`, {
            responseType: 'blob',
        })
        return response.data
    },

    getBatchProgress: async (batchId: string) => {
        const response = await axiosInstance.get(`/progress/batch/${batchId}`)
        return response.data
    },
}