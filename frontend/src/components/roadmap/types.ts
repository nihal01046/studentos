export interface InterviewQuestion {
  question: string;
  answer: string;
}

export interface StudyNote {
  slug: string;
  name: string;
  category: string;
  overview: string;
  roadmap: {
    beginner: string[];
    intermediate: string[];
    advanced: string[];
  };
  key_notes: string[];
  practice_project: string;
  interview_questions: InterviewQuestion[];
}

export interface StudyStage {
  task_id: string;
  stage_key: "beginner" | "intermediate" | "advanced" | "practice_project";
  label: string;
  title: string;
  status: "pending" | "in_progress" | "completed" | "skipped";
  order: number;
}

export interface StudyNoteDetailResponse extends StudyNote {
  student_progress: {
    current_level: number;
    required_level: number | null;
  };
}

export interface StudyNotesCatalogResponse {
  categories: string[];
  total: number;
  notes: StudyNote[];
}
