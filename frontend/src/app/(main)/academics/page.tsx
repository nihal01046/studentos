"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  GraduationCap,
  Calendar,
  AlertCircle,
  Clock,
  Plus,
  BookOpen,
  CheckCircle2,
  FileText,
  Target,
  Sparkles,
  ChevronRight,
  X,
} from "lucide-react";

interface SubjectUnit {
  id: string;
  title: string;
  order: number;
  status: string;
}

interface Subject {
  id: string;
  name: string;
  code: string;
  semester: number;
  credits: number;
  color: string;
  units: SubjectUnit[];
}

interface Deadline {
  id: string;
  type: "assignment" | "exam";
  title: string;
  subject_name: string;
  subject_code: string;
  subject_color: string;
  date: string;
  days_remaining: number;
  urgency: "critical" | "high" | "medium" | "low";
  status?: string;
  target_marks?: number;
  max_marks?: number;
}

interface ExamPlan {
  exam_id: string;
  exam_title: string;
  subject_name: string;
  exam_date: string;
  days_remaining: number;
  target_marks: number;
  total_sessions: number;
  schedule: Array<{
    day_number: number;
    date: string;
    session_title: string;
    focus_units: string[];
    allocated_minutes: number;
  }>;
}

export default function AcademicsPage() {
  const queryClient = useQueryClient();
  const [showSubjectModal, setShowSubjectModal] = useState(false);
  const [showDeadlineModal, setShowDeadlineModal] = useState(false);
  const [activeExamPlanId, setActiveExamPlanId] = useState<string | null>(null);

  // Form states
  const [subjName, setSubjName] = useState("");
  const [subjCode, setSubjCode] = useState("");
  const [subjSem, setSubjSem] = useState(3);
  const [subjCredits, setSubjCredits] = useState(4);

  const [deadlineType, setDeadlineType] = useState<"assignment" | "exam">("assignment");
  const [deadlineSubjectId, setDeadlineSubjectId] = useState("");
  const [deadlineTitle, setDeadlineTitle] = useState("");
  const [deadlineDate, setDeadlineDate] = useState("");
  const [deadlineMarks, setDeadlineMarks] = useState(80);

  // Queries
  const { data: subjects, isLoading: loadingSubjects } = useQuery<Subject[]>({
    queryKey: ["subjects"],
    queryFn: () => apiClient<Subject[]>("/api/v1/academics/subjects/"),
  });

  const { data: deadlines, isLoading: loadingDeadlines } = useQuery<Deadline[]>({
    queryKey: ["academic-deadlines"],
    queryFn: () => apiClient<Deadline[]>("/api/v1/academics/deadlines/"),
  });

  const { data: examPlan, isLoading: loadingPlan } = useQuery<ExamPlan>({
    queryKey: ["exam-plan", activeExamPlanId],
    queryFn: () => apiClient<ExamPlan>(`/api/v1/academics/exams/${activeExamPlanId}/plan/`),
    enabled: !!activeExamPlanId,
  });

  // Mutations
  const createSubjectMutation = useMutation({
    mutationFn: (payload: any) =>
      apiClient("/api/v1/academics/subjects/", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      setShowSubjectModal(false);
      setSubjName("");
      setSubjCode("");
    },
  });

  const createDeadlineMutation = useMutation({
    mutationFn: (payload: any) => {
      const endpoint =
        deadlineType === "assignment"
          ? "/api/v1/academics/assignments/"
          : "/api/v1/academics/exams/";
      const body =
        deadlineType === "assignment"
          ? {
              subject_id: deadlineSubjectId,
              title: deadlineTitle,
              due_date: deadlineDate,
              max_marks: deadlineMarks,
            }
          : {
              subject_id: deadlineSubjectId,
              title: deadlineTitle,
              exam_date: deadlineDate,
              target_marks: deadlineMarks,
            };

      return apiClient(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["academic-deadlines"] });
      queryClient.invalidateQueries({ queryKey: ["subjects"] });
      setShowDeadlineModal(false);
      setDeadlineTitle("");
      setDeadlineDate("");
    },
  });

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Academic Hub & Exam Planner
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-primary/10 text-primary">
              Phase 4 Live
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Track coursework, assignment deadlines, and deterministic revision pacing alongside placement prep.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowSubjectModal(true)}
            className="flex items-center gap-1.5 px-3 py-2 bg-secondary text-secondary-foreground text-xs font-semibold rounded-lg hover:bg-secondary/80 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" /> Add Subject
          </button>
          <button
            onClick={() => setShowDeadlineModal(true)}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" /> Add Deadline / Exam
          </button>
        </div>
      </div>

      {/* Upcoming Deadlines Widget */}
      <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4 text-primary" />
            <h2 className="text-sm font-bold text-foreground">Upcoming Deadlines & Exam Calendar</h2>
          </div>
          <span className="text-xs text-muted-foreground font-mono">
            {deadlines?.length || 0} active item(s)
          </span>
        </div>

        {deadlines && deadlines.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
            {deadlines.map((d) => {
              const urgencyColor =
                d.urgency === "critical"
                  ? "bg-destructive/15 text-destructive border-destructive/20"
                  : d.urgency === "high"
                  ? "bg-amber-500/15 text-amber-500 border-amber-500/20"
                  : "bg-blue-500/15 text-blue-500 border-blue-500/20";

              return (
                <div
                  key={`${d.type}-${d.id}`}
                  className="p-3.5 rounded-xl border border-border bg-background/50 hover:border-primary/40 transition-colors flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span
                        className={`text-[9px] font-bold px-2 py-0.5 rounded border uppercase tracking-wider ${urgencyColor}`}
                      >
                        {d.days_remaining <= 0
                          ? "Due Today"
                          : `${d.days_remaining}d remaining (${d.urgency})`}
                      </span>
                      <span className="text-[10px] text-muted-foreground uppercase font-bold tracking-wider">
                        {d.type}
                      </span>
                    </div>

                    <h4 className="text-sm font-bold text-foreground line-clamp-1">{d.title}</h4>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {d.subject_name} {d.subject_code && `(${d.subject_code})`}
                    </p>
                  </div>

                  <div className="mt-3 pt-2.5 border-t border-border flex items-center justify-between">
                    <span className="text-[11px] text-muted-foreground font-mono">{d.date}</span>
                    {d.type === "exam" && (
                      <button
                        onClick={() => setActiveExamPlanId(d.id)}
                        className="text-[11px] font-semibold text-primary hover:underline flex items-center gap-0.5"
                      >
                        Revision Plan <ChevronRight className="w-3 h-3" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="py-8 text-center text-xs text-muted-foreground border border-dashed border-border rounded-xl">
            No upcoming assignments or exams registered. Click &ldquo;Add Deadline / Exam&rdquo; to schedule one.
          </div>
        )}
      </div>

      {/* Subjects & Coursework Grid */}
      <div className="space-y-4">
        <h2 className="text-base font-bold text-foreground">Registered Semester Subjects</h2>

        {subjects && subjects.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {subjects.map((subj) => (
              <div
                key={subj.id}
                className="p-4 rounded-xl border border-border bg-card shadow-sm hover:border-primary/40 transition-colors"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-muted text-muted-foreground uppercase">
                      Sem {subj.semester} &bull; {subj.credits} Credits
                    </span>
                    <h3 className="text-sm font-bold text-foreground mt-2">{subj.name}</h3>
                    <p className="text-xs text-muted-foreground">{subj.code || "Coursework"}</p>
                  </div>
                  <div
                    className="w-3 h-3 rounded-full mt-1 shrink-0"
                    style={{ backgroundColor: subj.color || "#3b82f6" }}
                  />
                </div>

                <div className="mt-4 pt-3 border-t border-border text-xs text-muted-foreground flex justify-between">
                  <span>{subj.units?.length || 0} Syllabus Units</span>
                  <span className="font-semibold text-foreground">Active</span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="py-12 text-center border border-dashed border-border rounded-xl">
            <BookOpen className="w-8 h-8 text-muted-foreground mx-auto mb-2" />
            <h3 className="text-sm font-semibold text-foreground">No Subjects Added</h3>
            <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
              Add your current semester subjects to generate custom revision plans and track syllabus completion.
            </p>
          </div>
        )}
      </div>

      {/* Exam Revision Plan Modal */}
      {activeExamPlanId && examPlan && (
        <div className="fixed inset-0 z-50 bg-background/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-card border border-border rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div>
                <h3 className="text-base font-bold text-foreground">
                  Exam Revision Plan: {examPlan.exam_title}
                </h3>
                <p className="text-xs text-muted-foreground">
                  {examPlan.subject_name} &bull; Exam Date: {examPlan.exam_date} ({examPlan.days_remaining} days left)
                </p>
              </div>
              <button
                onClick={() => setActiveExamPlanId(null)}
                className="p-1 text-muted-foreground hover:text-foreground rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-2.5">
              {examPlan.schedule.map((session) => (
                <div
                  key={session.day_number}
                  className="p-3 rounded-lg border border-border bg-background/50 text-xs flex items-center justify-between"
                >
                  <div className="space-y-0.5">
                    <span className="text-[10px] font-bold text-primary">Day {session.day_number} ({session.date})</span>
                    <h5 className="font-semibold text-foreground">{session.session_title}</h5>
                    <p className="text-[11px] text-muted-foreground">
                      Focus: {session.focus_units.join(", ")}
                    </p>
                  </div>
                  <span className="text-[11px] font-mono text-muted-foreground shrink-0 ml-3">
                    {session.allocated_minutes}m
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Add Subject Modal */}
      {showSubjectModal && (
        <div className="fixed inset-0 z-50 bg-background/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-card border border-border rounded-xl max-w-md w-full p-5 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <h3 className="text-sm font-bold text-foreground">Add Academic Subject</h3>
              <button
                onClick={() => setShowSubjectModal(false)}
                className="text-muted-foreground hover:text-foreground"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="font-semibold text-foreground block mb-1">Subject Name</label>
                <input
                  type="text"
                  placeholder="e.g. Operating Systems"
                  value={subjName}
                  onChange={(e) => setSubjName(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                />
              </div>

              <div>
                <label className="font-semibold text-foreground block mb-1">Subject Code</label>
                <input
                  type="text"
                  placeholder="e.g. CS302"
                  value={subjCode}
                  onChange={(e) => setSubjCode(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-semibold text-foreground block mb-1">Semester</label>
                  <input
                    type="number"
                    min="1"
                    max="10"
                    value={subjSem}
                    onChange={(e) => setSubjSem(parseInt(e.target.value, 10))}
                    className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                </div>
                <div>
                  <label className="font-semibold text-foreground block mb-1">Credits</label>
                  <input
                    type="number"
                    min="1"
                    max="10"
                    value={subjCredits}
                    onChange={(e) => setSubjCredits(parseInt(e.target.value, 10))}
                    className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                </div>
              </div>

              <button
                onClick={() =>
                  createSubjectMutation.mutate({
                    name: subjName,
                    code: subjCode,
                    semester: subjSem,
                    credits: subjCredits,
                  })
                }
                disabled={!subjName || createSubjectMutation.isPending}
                className="w-full py-2.5 bg-primary text-primary-foreground font-semibold rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50 mt-2"
              >
                {createSubjectMutation.isPending ? "Adding..." : "Save Subject"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Add Deadline / Exam Modal */}
      {showDeadlineModal && (
        <div className="fixed inset-0 z-50 bg-background/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-card border border-border rounded-xl max-w-md w-full p-5 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-2">
              <h3 className="text-sm font-bold text-foreground">Add Academic Deadline or Exam</h3>
              <button
                onClick={() => setShowDeadlineModal(false)}
                className="text-muted-foreground hover:text-foreground"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="flex items-center gap-2 bg-muted p-1 rounded-lg">
                <button
                  type="button"
                  onClick={() => setDeadlineType("assignment")}
                  className={`flex-1 py-1 rounded-md font-semibold text-center ${
                    deadlineType === "assignment"
                      ? "bg-card text-foreground shadow-sm"
                      : "text-muted-foreground"
                  }`}
                >
                  Assignment
                </button>
                <button
                  type="button"
                  onClick={() => setDeadlineType("exam")}
                  className={`flex-1 py-1 rounded-md font-semibold text-center ${
                    deadlineType === "exam"
                      ? "bg-card text-foreground shadow-sm"
                      : "text-muted-foreground"
                  }`}
                >
                  Exam
                </button>
              </div>

              <div>
                <label className="font-semibold text-foreground block mb-1">Subject</label>
                <select
                  value={deadlineSubjectId}
                  onChange={(e) => setDeadlineSubjectId(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                >
                  <option value="">Select subject...</option>
                  {subjects?.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.code || `Sem ${s.semester}`})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="font-semibold text-foreground block mb-1">Title</label>
                <input
                  type="text"
                  placeholder={deadlineType === "assignment" ? "e.g. Lab 2 Implementation" : "e.g. Midterm Internal 1"}
                  value={deadlineTitle}
                  onChange={(e) => setDeadlineTitle(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-semibold text-foreground block mb-1">Due / Exam Date</label>
                  <input
                    type="date"
                    value={deadlineDate}
                    onChange={(e) => setDeadlineDate(e.target.value)}
                    className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                </div>
                <div>
                  <label className="font-semibold text-foreground block mb-1">
                    {deadlineType === "assignment" ? "Max Marks" : "Target Marks"}
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="100"
                    value={deadlineMarks}
                    onChange={(e) => setDeadlineMarks(parseInt(e.target.value, 10))}
                    className="w-full bg-background border border-border rounded-lg px-3 py-2 text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                </div>
              </div>

              <button
                onClick={() => createDeadlineMutation.mutate({})}
                disabled={!deadlineSubjectId || !deadlineTitle || !deadlineDate || createDeadlineMutation.isPending}
                className="w-full py-2.5 bg-primary text-primary-foreground font-semibold rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50 mt-2"
              >
                {createDeadlineMutation.isPending ? "Adding..." : "Save Deadline"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
