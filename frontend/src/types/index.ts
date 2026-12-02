export interface SearchRequest {
    username: string;
    email?: string;
    phone?: string;
    full_name?: string;
    search_mode: 'fast' | 'balanced' | 'deep';
    report_format: ('json' | 'text' | 'pdf')[];
}

export interface SearchResponse {
    search_id: string;
    status: 'started' | 'running' | 'completed' | 'failed';
    estimated_time: number;
    message: string;
}

export interface ProgressData {
    current_phase: string;
    percentage: number;
    current_tool: string;
    message: string;
}

export interface StatusResponse {
    search_id: string;
    status: 'running' | 'completed' | 'failed';
    username: string;
    progress: ProgressData;
    started_at: string;
    completed_at: string | null;
}

export interface Match {
    platform: string;
    username: string;
    url: string;
    full_name: string;
    confidence: number;
    tier: 'strong_match' | 'possible_match' | 'needs_review';
}

export interface RefinedProfile {
    strong_matches: Match[];
    possible_matches: Match[];
    needs_review: Match[];
}

export interface KeyClaim {
    claim: string;
    confidence: 'HIGH' | 'MEDIUM' | 'LOW';
    evidence_count: number;
}

export interface ExecutiveSummary {
    narrative: string;
    key_claims: KeyClaim[];
}

export interface ResultsData {
    platform_count: number;
    adjusted_confidence: number;
    execution_time: number;
    refined_profile: RefinedProfile;
    executive_summary: ExecutiveSummary;
    json_export_path: string;
    pdf_report_path: string;
}

export interface ResultsResponse {
    search_id: string;
    status: 'completed';
    data: ResultsData;
    database_save: string;
}

export interface Report {
    report_id: string;
    search_username: string;
    created_at: string;
    platform_count: number;
    confidence: number;
    status: 'completed' | 'failed';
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

export interface SearchRecord {
    searchId: string;
    username: string;
    confidence: number;
    platforms: number;
    createdAt: string;
    status: string;
}

export interface Notification {
    id: string;
    type: 'success' | 'error' | 'warning' | 'info';
    message: string;
    duration?: number;
}

export interface UIContextType {
    theme: 'dark' | 'light';
    sidebarOpen: boolean;
    notifications: Notification[];
    toggleSidebar: () => void;
    addNotification: (notification: Omit<Notification, 'id'>) => void;
    removeNotification: (id: string) => void;
}