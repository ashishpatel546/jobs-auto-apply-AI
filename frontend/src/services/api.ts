import axios, { AxiosInstance } from 'axios';

const API_BASE_URL =
  process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000';

export interface JobPreferences {
  keywords: string[];
  locations: string[];
  job_types: string[];
  experience_levels: string[];
  min_salary?: number;
  max_applications_per_day: number;
}

export interface UserProfile {
  user_id: string;
  full_name: string;
  email: string;
  phone?: string;
  resume_url?: string;
  skills: string[];
  experience_years: number;
  education?: string;
  preferences: JobPreferences;
  created_at: string;
  updated_at: string;
}

export enum ApplicationStatus {
  PENDING = 'pending',
  PROCESSING = 'processing',
  SUCCESS = 'success',
  FAILED = 'failed',
  SKIPPED = 'skipped',
}

export interface ApplicationResult {
  application_id: string;
  job_id: string;
  user_id: string;
  status: ApplicationStatus;
  job_title: string;
  company: string;
  match_score?: number;
  applied_at: string;
  error_message?: string;
  cover_letter?: string;
}

export interface AutoApplyRequest {
  user_id: string;
  max_applications?: number;
}

export interface AutoApplyStatusRequest {
  request_id: string;
  user_id: string;
  status: string;
  message: string;
  started_at: string;
}

export interface AutoApplyResponse {
  request_id: string;
  user_id: string;
  status: string;
  total_jobs_found: number;
  applications_submitted: number;
  applications_failed: number;
  applications_skipped: number;
  results: ApplicationResult[];
  started_at: string;
  completed_at?: string;
}

export interface ApplicationStatusResponse {
  application_id: string;
  status: ApplicationStatus;
  job_title: string;
  company: string;
  applied_at: string;
  details?: Record<string, any>;
}

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 300000, // 5 minutes for auto-apply requests (AI processing takes time)
    });
  }

  async triggerAutoApply(
    request: AutoApplyRequest
  ): Promise<AutoApplyStatusRequest> {
    const response = await this.client.post<AutoApplyStatusRequest>(
      '/api/v1/auto-apply',
      request
    );
    return response.data;
  }

  async getAutoApplyStatus(requestId: string): Promise<AutoApplyResponse> {
    const response = await this.client.get<AutoApplyResponse>(
      `/api/v1/auto-apply/status/${requestId}`
    );
    return response.data;
  }

  async getApplicationStatus(
    applicationId: string
  ): Promise<ApplicationStatusResponse> {
    const response = await this.client.get<ApplicationStatusResponse>(
      `/api/v1/applications/${applicationId}`
    );
    return response.data;
  }

  async getUserApplications(
    userId: string,
    limit: number = 50
  ): Promise<ApplicationResult[]> {
    const response = await this.client.get<ApplicationResult[]>(
      `/api/v1/users/${userId}/applications`,
      { params: { limit } }
    );
    return response.data;
  }

  async getUserProfile(userId: string): Promise<UserProfile> {
    const response = await this.client.get<UserProfile>(
      `/api/v1/users/${userId}/profile`
    );
    return response.data;
  }

  async getUserAutoApplyHistory(
    userId: string,
    limit: number = 50
  ): Promise<AutoApplyResponse[]> {
    const response = await this.client.get<AutoApplyResponse[]>(
      `/api/v1/users/${userId}/auto-apply-requests`,
      { params: { limit } }
    );
    return response.data;
  }

  async checkHealth(): Promise<any> {
    const response = await this.client.get('/health');
    return response.data;
  }
}

export const apiService = new ApiService();
