import axiosInstance from './api';

export interface Report {
    report_id: string;
    search_username: string;
    search_email?: string;
    created_at: string;
    platform_count: number;
    confidence: number;
    status: string;
}

export interface ReportsResponse {
    reports: Report[];
    pagination: {
        current_page: number;
        total_pages: number;
        total_reports: number;
        per_page: number;
    };
}

export const reportService = {
    // ✅ FIX: Changed from '/reports/recent' to '/reports'
    getRecentReports: async (page: number = 1, limit: number = 10): Promise<ReportsResponse> => {
        const response = await axiosInstance.get<ReportsResponse>('/reports', {
            params: { page, limit },
        });
        return response.data;
    },

    downloadReport: async (
        reportId: string,
        format: 'pdf' | 'json' | 'text'
    ): Promise<Blob> => {
        const response = await axiosInstance.get(
            `/reports/${reportId}/download?format=${format}`,
            {
                responseType: 'blob',
            }
        );
        return response.data;
    },
};