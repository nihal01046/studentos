export interface ApiResponse<T = any> {
  success: boolean;
  data: T;
  message: string;
}

export interface ApiError {
  success: false;
  error: {
    code: string;
    message: string;
    details: Record<string, string[] | number[] | Record<string, any>>;
  };
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone_number?: string | null;
  role: "student" | "mentor" | "tpo" | "admin";
  plan: "free" | "pro";
  is_staff: boolean;
  is_email_verified: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export interface StudentProfile {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  college?: number | null;
  college_name_override?: string;
  course: string;
  branch: string;
  current_year?: number | null;
  current_semester?: number | null;
  graduation_year?: number | null;
  state: string;
  city: string;
  timezone: string;
  target_job_role_title: string;
  target_salary_min?: string | null;
  target_salary_max?: string | null;
  currency: string;
  preferred_work_mode: "remote" | "onsite" | "hybrid" | "any";
  preferred_locations: string[];
  daily_study_minutes: number;
  github_username: string;
  linkedin_url: string;
  onboarding_step: number;
  onboarding_completed: boolean;
  onboarding_completed_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface OnboardingStepMeta {
  number: number;
  key: string;
  title: string;
  required: boolean;
  deferred: boolean;
  deferred_note?: string | null;
  is_complete: boolean;
}

export interface OnboardingSummary {
  current_step: number;
  total_steps: number;
  completed_steps: number[];
  missing_required: number[];
  is_completed: boolean;
  completed_at?: string | null;
  onboarding_data?: Record<string, any>;
  steps: OnboardingStepMeta[];
}
