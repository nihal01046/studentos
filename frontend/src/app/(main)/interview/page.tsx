"use client";

import React, { useMemo, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  Bot,
  Code2,
  Send,
  Play,
  CheckCircle2,
  AlertCircle,
  Plus,
  Trash2,
} from "lucide-react";

interface InterviewMessage {
  id: string;
  role: "interviewer" | "candidate";
  content: string;
  created_at: string;
}

interface AnswerAnalysis {
  quality: "strong" | "partial" | "needs_detail";
  word_count: number;
  detected_concepts: string[];
  has_tradeoffs: boolean;
  has_metrics: boolean;
  covered_aspects: string[];
  missing_aspects: string[];
}

interface InterviewMessageResponse extends InterviewMessage {
  mode?: string;
  mode_notice?: string;
  analysis?: AnswerAnalysis;
}

interface InterviewSession {
  id: string;
  title: string;
  role_title?: string;
  interview_type: string;
  status: "in_progress" | "completed";
  overall_score: number | null;
  technical_score: number | null;
  communication_score: number | null;
  rubric_feedback: any;
  messages: InterviewMessage[];
  created_at?: string;
}

interface DSAProblem {
  id: string;
  title: string;
  slug: string;
  difficulty: "easy" | "medium" | "hard";
  topic: string;
  description: string;
  starter_code: string;
}

interface MentorCitation {
  label: string;
  value: string;
}

interface MentorHistoryMessage {
  id: string;
  sender: "student" | "mentor";
  message: string;
  citations?: MentorCitation[];
  created_at?: string;
}

interface MentorHistoryResponse {
  conversation_id: string | null;
  messages: MentorHistoryMessage[];
}

interface MentorResponse {
  mode?: string;
  mode_notice?: string;
  advice: string;
  citations: MentorCitation[];
}

interface DSASubmissionResult {
  id?: string;
  status: string;
  passed: boolean | null;
  runtime_ms: number | null;
  stdout?: string;
  stderr?: string;
  test_results?: Array<Record<string, any>>;
}

export default function InterviewPage() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"simulator" | "dsa" | "mentor">("simulator");

  // Interview simulator states
  const [selectedType, setSelectedType] = useState("technical");
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null);
  const [candidateMessage, setCandidateMessage] = useState("");
  const [interviewNotice, setInterviewNotice] = useState<string | null>(null);
  const [interviewError, setInterviewError] = useState<string | null>(null);
  const [lastTurnAnalysis, setLastTurnAnalysis] = useState<AnswerAnalysis | null>(null);

  // DSA states
  const [selectedProblem, setSelectedProblem] = useState<DSAProblem | null>(null);
  const [dsaLanguage, setDsaLanguage] = useState<"python" | "javascript" | "cpp" | "java">("python");
  const [dsaCode, setDsaCode] = useState("");
  const [dsaResult, setDsaResult] = useState<DSASubmissionResult | null>(null);
  const [dsaError, setDsaError] = useState<string | null>(null);

  // Mentor states
  const [mentorQuery, setMentorQuery] = useState("");
  const [mentorError, setMentorError] = useState<string | null>(null);

  // Queries
  const { data: sessions = [], isLoading: loadingSessions } = useQuery<InterviewSession[]>({
    queryKey: ["interviews"],
    queryFn: () => apiClient<InterviewSession[]>("/api/v1/interviews/"),
  });

  const activeSession = useMemo(() => {
    if (!sessions.length) return undefined;
    if (selectedSessionId) {
      return sessions.find((s) => s.id === selectedSessionId) || sessions[0];
    }
    return sessions[0];
  }, [sessions, selectedSessionId]);

  const { data: problems } = useQuery<DSAProblem[]>({
    queryKey: ["dsa-problems"],
    queryFn: () => apiClient<DSAProblem[]>("/api/v1/dsa/problems/"),
  });

  const { data: mentorHistory, isLoading: loadingMentorHistory } = useQuery<MentorHistoryResponse>({
    queryKey: ["mentor-history"],
    queryFn: () => apiClient<MentorHistoryResponse>("/api/v1/mentor/chat/"),
  });

  // Mutations
  const startSessionMutation = useMutation({
    mutationFn: (type: string) =>
      apiClient<InterviewSession>("/api/v1/interviews/", {
        method: "POST",
        body: JSON.stringify({ interview_type: type }),
      }),
    onSuccess: (created) => {
      setInterviewError(null);
      setInterviewNotice(null);
      setLastTurnAnalysis(null);
      setSelectedSessionId(created.id);
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
    },
    onError: (err: any) => {
      setInterviewError(err?.error?.message || "Failed to start interview session.");
    },
  });

  const sendMessageMutation = useMutation({
    mutationFn: ({ sessionId, content }: { sessionId: string; content: string }) =>
      apiClient<InterviewMessageResponse>(`/api/v1/interviews/${sessionId}/messages/`, {
        method: "POST",
        body: JSON.stringify({ content }),
      }),
    onSuccess: (data) => {
      setInterviewError(null);
      setCandidateMessage("");
      setLastTurnAnalysis(data.analysis || null);
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
    },
    onError: (err: any) => {
      setInterviewError(err?.error?.message || "Failed to send answer for analysis.");
    },
  });

  const evaluateMutation = useMutation({
    mutationFn: (sessionId: string) =>
      apiClient(`/api/v1/interviews/${sessionId}/evaluate/`, {
        method: "POST",
      }),
    onSuccess: () => {
      setInterviewError(null);
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      setInterviewNotice(
        "Interview evaluated using deterministic 60% technical depth / 40% communication clarity rubric."
      );
    },
    onError: (err: any) => {
      setInterviewError(err?.error?.message || "Failed to evaluate interview session.");
    },
  });

  const submitDsaMutation = useMutation({
    mutationFn: (payload: { problem_id: string; code: string; language: string }) =>
      apiClient<DSASubmissionResult>("/api/v1/dsa/submissions/", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: (data) => {
      setDsaError(null);
      setDsaResult(data);
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
    },
    onError: (err: any) => {
      setDsaResult(null);
      const msg = err?.error?.message || "DSA judge execution failed or is unavailable.";
      setDsaError(msg);
    },
  });

  const askMentorMutation = useMutation({
    mutationFn: (message: string) =>
      apiClient<MentorResponse>("/api/v1/mentor/chat/", {
        method: "POST",
        body: JSON.stringify({ message }),
      }),
    onSuccess: () => {
      setMentorError(null);
      setMentorQuery("");
      queryClient.invalidateQueries({ queryKey: ["mentor-history"] });
    },
    onError: (err: any) => {
      setMentorError(err?.error?.message || "Failed to analyze your question.");
    },
  });

  const clearMentorMutation = useMutation({
    mutationFn: () =>
      apiClient("/api/v1/mentor/chat/", {
        method: "DELETE",
      }),
    onSuccess: () => {
      setMentorError(null);
      queryClient.invalidateQueries({ queryKey: ["mentor-history"] });
    },
  });

  const submitCandidateAnswer = () => {
    if (!activeSession || !candidateMessage.trim() || sendMessageMutation.isPending) return;
    sendMessageMutation.mutate({
      sessionId: activeSession.id,
      content: candidateMessage.trim(),
    });
  };

  const handleSendMentor = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = mentorQuery.trim();
    if (!trimmed || askMentorMutation.isPending) return;
    askMentorMutation.mutate(trimmed);
  };

  const mentorMessages = mentorHistory?.messages ?? [];

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Technical Interview Simulator &amp; Grounded Mentor
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-indigo-50 dark:bg-indigo-950/60 text-[#4338CA] dark:text-[#A5B4FC] border border-indigo-200 dark:border-indigo-800">
              Deterministic Mode
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Input-analyzing interview follow-ups (zero canned praise), 60/40 deterministic rubric scoring, and isolated DSA verification.
          </p>
        </div>

        {/* Tab switch */}
        <div className="flex flex-wrap items-center gap-1 bg-muted p-1 rounded-lg shrink-0" role="tablist" aria-label="Interview Prep Sections">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "simulator"}
            onClick={() => setActiveTab("simulator")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] ${
              activeTab === "simulator"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Mock Interview
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "dsa"}
            onClick={() => setActiveTab("dsa")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] ${
              activeTab === "dsa"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            DSA Track ({problems?.length || 0})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "mentor"}
            onClick={() => setActiveTab("mentor")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] ${
              activeTab === "mentor"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Mentor (Analyzer)
          </button>
        </div>
      </div>

      {interviewNotice && (
        <div role="status" className="rounded-lg border border-green-300 dark:border-green-800 bg-green-50 dark:bg-green-950/30 p-3 text-xs text-[#166534] dark:text-[#4ADE80] flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{interviewNotice}</span>
        </div>
      )}

      {interviewError && (
        <div role="alert" className="rounded-lg border border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-950/30 p-3 text-xs text-[#B91C1C] dark:text-[#FCA5A5] flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" aria-hidden="true" />
          <span>{interviewError}</span>
        </div>
      )}

      {/* TAB 1: INTERVIEW SIMULATOR */}
      {activeTab === "simulator" && (
        <div className="space-y-4">
          {loadingSessions ? (
            <div className="py-12 text-center text-xs text-muted-foreground">
              Loading interview sessions...
            </div>
          ) : !activeSession ? (
            <div className="p-8 rounded-xl border border-dashed border-border bg-card text-center space-y-4">
              <Bot className="w-10 h-10 text-[#4338CA] dark:text-[#A5B4FC] mx-auto" aria-hidden="true" />
              <div>
                <h2 className="text-base font-bold text-foreground">Start a New Mock Interview</h2>
                <p className="text-xs text-muted-foreground mt-1 max-w-md mx-auto">
                  Practice answering role-specific architectural, algorithmic, system design, or STAR behavioral questions. Follow-ups analyze what you write.
                </p>
              </div>

              <div className="flex flex-col sm:flex-row items-center justify-center gap-3 max-w-md mx-auto">
                <label htmlFor="interview-type-empty" className="sr-only">Interview Type</label>
                <select
                  id="interview-type-empty"
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                  className="bg-background border border-[#64748B] rounded-lg px-3 py-2 text-xs font-semibold text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] w-full"
                >
                  <option value="technical">Technical Depth &amp; Architecture</option>
                  <option value="dsa">DSA &amp; Algorithms</option>
                  <option value="system_design">System Design &amp; Tradeoffs</option>
                  <option value="behavioral">HR &amp; Structured Communication</option>
                </select>

                <button
                  type="button"
                  onClick={() => startSessionMutation.mutate(selectedType)}
                  disabled={startSessionMutation.isPending}
                  className="w-full sm:w-auto px-4 py-2 bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:text-[#0F172A] text-white text-xs font-semibold rounded-lg transition-colors whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                >
                  Start Session
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Fast Session Controls Bar */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-card p-3.5 shadow-sm">
                <div className="flex flex-wrap items-center gap-2 min-w-0">
                  <label htmlFor="session-history-select" className="text-xs font-semibold text-muted-foreground">
                    Session:
                  </label>
                  <select
                    id="session-history-select"
                    value={activeSession.id}
                    onChange={(e) => {
                      setSelectedSessionId(e.target.value);
                      setLastTurnAnalysis(null);
                      setInterviewNotice(null);
                    }}
                    className="max-w-full sm:max-w-xs rounded-lg border border-[#64748B] bg-background px-2.5 py-1.5 text-xs font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                  >
                    {sessions.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.title} ({s.status === "completed" && s.overall_score !== null ? `${s.overall_score}/100` : "In Progress"})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <label htmlFor="interview-type-new" className="sr-only">New interview track</label>
                  <select
                    id="interview-type-new"
                    value={selectedType}
                    onChange={(e) => setSelectedType(e.target.value)}
                    className="rounded-lg border border-[#64748B] bg-background px-2.5 py-1.5 text-xs font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                  >
                    <option value="technical">Technical Depth</option>
                    <option value="dsa">DSA &amp; Algorithms</option>
                    <option value="system_design">System Design</option>
                    <option value="behavioral">Behavioral (STAR)</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => startSessionMutation.mutate(selectedType)}
                    disabled={startSessionMutation.isPending}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:text-[#0F172A] px-3 py-1.5 text-xs font-semibold text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                  >
                    <Plus className="w-3.5 h-3.5" aria-hidden="true" />
                    New Session
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                {/* Dialogue Transcript */}
                <div className="lg:col-span-8 space-y-4 min-w-0">
                  <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                      <div className="min-w-0">
                        <h2 className="text-sm font-bold text-foreground break-words">{activeSession.title}</h2>
                        <span className="text-[10px] text-muted-foreground uppercase font-mono">
                          Status: {activeSession.status.replace("_", " ")}
                        </span>
                      </div>

                      {activeSession.status === "in_progress" && (
                        <button
                          type="button"
                          onClick={() => evaluateMutation.mutate(activeSession.id)}
                          disabled={evaluateMutation.isPending}
                          className="px-3 py-1.5 bg-[#166534] text-white text-xs font-semibold rounded-lg hover:bg-emerald-800 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                        >
                          {evaluateMutation.isPending ? "Grading..." : "Finish & Evaluate"}
                        </button>
                      )}
                    </div>

                    {/* Messages Feed */}
                    <div className="space-y-3.5 max-h-[460px] overflow-y-auto pr-1">
                      {activeSession.messages?.map((msg) => (
                        <div
                          key={msg.id}
                          className={`p-3.5 rounded-xl text-xs leading-relaxed max-w-xl whitespace-pre-line ${
                            msg.role === "interviewer"
                              ? "bg-muted/50 border border-border text-foreground"
                              : "bg-[#4338CA] text-white dark:bg-[#A5B4FC] dark:text-[#0F172A] ml-auto shadow-sm"
                          }`}
                        >
                          <span className="text-[10px] font-bold block mb-1 uppercase tracking-wider opacity-75">
                            {msg.role === "interviewer" ? "Interviewer (Input Analysis)" : "You (Candidate)"}
                          </span>
                          {msg.content}
                        </div>
                      ))}
                    </div>

                    {/* Real-Time Answer Input Analysis Breakdown */}
                    {lastTurnAnalysis && (
                      <div className="rounded-lg border border-indigo-200 dark:border-indigo-900/60 bg-indigo-50/70 dark:bg-indigo-950/30 p-3 text-xs space-y-1.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-bold text-[#4338CA] dark:text-[#A5B4FC]">
                            Last Answer Analysis ({lastTurnAnalysis.word_count} words)
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold border ${
                              lastTurnAnalysis.quality === "strong"
                                ? "border-green-300 bg-green-50 text-[#166534] dark:border-green-800 dark:bg-green-950/50 dark:text-[#4ADE80]"
                                : lastTurnAnalysis.quality === "partial"
                                ? "border-amber-300 bg-amber-50 text-[#92400E] dark:border-amber-800 dark:bg-amber-950/40 dark:text-[#FBBF24]"
                                : "border-red-300 bg-red-50 text-[#B91C1C] dark:border-red-800 dark:bg-red-950/40 dark:text-[#FCA5A5]"
                            }`}
                          >
                            {lastTurnAnalysis.quality === "strong"
                              ? "Strong Depth"
                              : lastTurnAnalysis.quality === "partial"
                              ? "Partial Coverage"
                              : "Needs Concrete Detail"}
                          </span>
                        </div>
                        {lastTurnAnalysis.detected_concepts.length > 0 && (
                          <div className="flex flex-wrap gap-1">
                            {lastTurnAnalysis.detected_concepts.map((c) => (
                              <span
                                key={c}
                                className="rounded bg-white dark:bg-slate-800 border border-indigo-200 dark:border-indigo-800 px-1.5 py-0.5 font-mono text-[10px] text-foreground"
                              >
                                {c}
                              </span>
                            ))}
                          </div>
                        )}
                        {lastTurnAnalysis.missing_aspects.length > 0 && (
                          <p className="text-[11px] text-slate-700 dark:text-slate-300">
                            Missing / Probe target: <strong>{lastTurnAnalysis.missing_aspects.join(", ")}</strong>
                          </p>
                        )}
                      </div>
                    )}

                    {/* Input Form */}
                    {activeSession.status === "in_progress" && (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          submitCandidateAnswer();
                        }}
                        className="pt-3 border-t border-border space-y-2"
                      >
                        <label htmlFor="interview-answer-input" className="block text-[11px] font-semibold text-muted-foreground">
                          Your Answer (Ctrl+Enter to send)
                        </label>
                        <div className="flex flex-col sm:flex-row gap-2">
                          <textarea
                            id="interview-answer-input"
                            rows={3}
                            placeholder="Explain your architecture, data structures, edge cases, and trade-offs in concrete detail..."
                            value={candidateMessage}
                            onChange={(e) => setCandidateMessage(e.target.value)}
                            onKeyDown={(e) => {
                              if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                                e.preventDefault();
                                submitCandidateAnswer();
                              }
                            }}
                            className="flex-1 bg-background border border-[#64748B] rounded-lg px-3 py-2 text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                          />
                          <button
                            type="submit"
                            disabled={!candidateMessage.trim() || sendMessageMutation.isPending}
                            className="sm:self-end px-4 py-2 bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:text-[#0F172A] text-white text-xs font-semibold rounded-lg disabled:opacity-50 flex items-center justify-center gap-1.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                          >
                            <Send className="w-3.5 h-3.5" aria-hidden="true" />
                            {sendMessageMutation.isPending ? "Analyzing..." : "Send"}
                          </button>
                        </div>
                      </form>
                    )}
                  </div>
                </div>

                {/* Rubric Evaluation Results */}
                <div className="lg:col-span-4 space-y-4 min-w-0">
                  <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
                    <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                      Rubric Evaluation Score
                    </span>

                    {activeSession.overall_score !== null ? (
                      <div className="space-y-4">
                        <div className="flex items-baseline gap-2">
                          <span className="text-4xl font-black text-foreground">
                            {activeSession.overall_score}
                          </span>
                          <span className="text-sm font-bold text-muted-foreground">/100</span>
                        </div>

                        <div className="space-y-2.5 pt-2 border-t border-border">
                          <div className="flex justify-between text-xs">
                            <span className="text-muted-foreground">Technical Depth (60%)</span>
                            <span className="font-semibold text-foreground">
                              {activeSession.technical_score}/100
                            </span>
                          </div>
                          <div className="flex justify-between text-xs">
                            <span className="text-muted-foreground">Communication Clarity (40%)</span>
                            <span className="font-semibold text-foreground">
                              {activeSession.communication_score}/100
                            </span>
                          </div>
                        </div>

                        {activeSession.rubric_feedback?.rubric_breakdown && (
                          <div className="pt-2 border-t border-border space-y-2 text-xs">
                            <p className="text-muted-foreground">
                              {activeSession.rubric_feedback.rubric_breakdown.technical_depth?.assessment}
                            </p>
                            <p className="text-muted-foreground">
                              {activeSession.rubric_feedback.rubric_breakdown.communication_clarity?.assessment}
                            </p>
                          </div>
                        )}

                        {Array.isArray(activeSession.rubric_feedback?.recommendations) &&
                          activeSession.rubric_feedback.recommendations.length > 0 && (
                            <div className="pt-2 border-t border-border space-y-1.5">
                              <span className="text-[11px] font-bold uppercase tracking-wider text-foreground block">
                                Focus Improvements
                              </span>
                              <ul className="space-y-1 text-[11px] text-muted-foreground list-disc list-inside">
                                {activeSession.rubric_feedback.recommendations.map(
                                  (rec: string, i: number) => (
                                    <li key={i}>{rec}</li>
                                  )
                                )}
                              </ul>
                            </div>
                          )}
                      </div>
                    ) : (
                      <div className="py-6 text-center text-xs text-muted-foreground">
                        Answer questions in the transcript and click &ldquo;Finish &amp; Evaluate&rdquo; to compute your 60/40 rubric breakdown.
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: DSA TRACK */}
      {activeTab === "dsa" && (
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
          {/* Problems List */}
          <div className="md:col-span-5 space-y-3 min-w-0">
            <h2 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
              Algorithmic Problem Track
            </h2>
            <div className="space-y-2">
              {problems?.map((prob) => {
                const isSelected = selectedProblem?.id === prob.id;
                const diffColor =
                  prob.difficulty === "easy"
                    ? "text-[#166534] bg-green-50 dark:text-[#4ADE80] dark:bg-green-950/40"
                    : prob.difficulty === "medium"
                    ? "text-[#92400E] bg-amber-50 dark:text-[#FBBF24] dark:bg-amber-950/40"
                    : "text-[#B91C1C] bg-red-50 dark:text-[#FCA5A5] dark:bg-red-950/40";

                return (
                  <button
                    key={prob.id}
                    type="button"
                    onClick={() => {
                      setSelectedProblem(prob);
                      setDsaCode(prob.starter_code);
                      setDsaResult(null);
                      setDsaError(null);
                    }}
                    className={`w-full text-left p-3.5 rounded-xl border cursor-pointer transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] ${
                      isSelected
                        ? "border-[#4338CA] bg-indigo-50/60 dark:bg-indigo-950/30 shadow-sm"
                        : "border-border bg-card hover:border-border/80"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase ${diffColor}`}>
                        {prob.difficulty}
                      </span>
                      <span className="text-[10px] text-muted-foreground">{prob.topic}</span>
                    </div>
                    <h3 className="text-xs font-bold text-foreground">{prob.title}</h3>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Problem Workspace & Code Editor */}
          <div className="md:col-span-7 space-y-4 min-w-0">
            {selectedProblem ? (
              <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-bold text-foreground">{selectedProblem.title}</h2>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded uppercase bg-muted text-muted-foreground">
                      {selectedProblem.topic}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground mt-2 leading-relaxed">
                    {selectedProblem.description}
                  </p>
                </div>

                {/* Code Editor Area */}
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                    <label htmlFor="dsa-code-editor" className="text-xs font-semibold text-muted-foreground font-mono">
                      Solution Code
                    </label>
                    <div className="flex items-center gap-2">
                      <label htmlFor="dsa-language-select" className="text-[11px] font-medium text-muted-foreground">
                        Language:
                      </label>
                      <select
                        id="dsa-language-select"
                        value={dsaLanguage}
                        onChange={(e) =>
                          setDsaLanguage(e.target.value as "python" | "javascript" | "cpp" | "java")
                        }
                        className="rounded border border-input bg-background px-2 py-1 text-xs font-mono text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                      >
                        <option value="python">Python 3</option>
                        <option value="javascript">JavaScript (Node)</option>
                        <option value="cpp">C++ 17</option>
                        <option value="java">Java 21</option>
                      </select>
                      <span className="text-[10px] text-muted-foreground font-mono">UTF-8</span>
                    </div>
                  </div>
                  <textarea
                    id="dsa-code-editor"
                    rows={12}
                    value={dsaCode}
                    onChange={(e) => setDsaCode(e.target.value)}
                    className="w-full bg-background border border-[#64748B] rounded-lg p-3 text-xs font-mono text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                  />
                </div>

                <div className="space-y-3 pt-2 border-t border-border">
                  {dsaError && (
                    <div
                      role="alert"
                      className="rounded-lg border border-amber-300 bg-amber-50 dark:bg-amber-950/30 p-3 text-xs text-amber-900 dark:text-amber-300 flex items-start gap-2"
                    >
                      <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" aria-hidden="true" />
                      <div>
                        <p className="font-semibold">Judge Execution Unavailable / Rejected</p>
                        <p className="mt-0.5">{dsaError}</p>
                      </div>
                    </div>
                  )}

                  {dsaResult && (
                    <div
                      role="status"
                      className={`rounded-lg border p-3 text-xs space-y-1 ${
                        dsaResult.passed
                          ? "border-green-300 bg-green-50 dark:bg-green-950/30 text-[#166534] dark:text-[#4ADE80]"
                          : "border-red-300 bg-red-50 dark:bg-red-950/30 text-[#B91C1C] dark:text-[#FCA5A5]"
                      }`}
                    >
                      <div className="font-semibold flex items-center gap-1.5">
                        {dsaResult.passed ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
                        <span>
                          Status: {dsaResult.status.replace("_", " ")}
                          {dsaResult.runtime_ms !== null && dsaResult.runtime_ms !== undefined
                            ? ` (${dsaResult.runtime_ms} ms)`
                            : ""}
                        </span>
                      </div>
                      {dsaResult.stderr && (
                        <pre className="whitespace-pre-wrap font-mono text-[11px] opacity-90">{dsaResult.stderr}</pre>
                      )}
                    </div>
                  )}

                  <div className="flex items-center justify-end">
                    <button
                      type="button"
                      onClick={() =>
                        submitDsaMutation.mutate({
                          problem_id: selectedProblem.id,
                          code: dsaCode,
                          language: dsaLanguage,
                        })
                      }
                      disabled={submitDsaMutation.isPending}
                      className="px-4 py-2 bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:text-[#0F172A] text-white text-xs font-semibold rounded-lg flex items-center gap-1.5 disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                    >
                      <Play className="w-3.5 h-3.5" aria-hidden="true" />
                      {submitDsaMutation.isPending ? "Running Sandbox..." : "Submit Solution"}
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-24 text-center border border-dashed border-border rounded-xl">
                <Code2 className="w-8 h-8 text-muted-foreground mx-auto mb-2" aria-hidden="true" />
                <h3 className="text-sm font-semibold text-foreground">Select a Coding Challenge</h3>
                <p className="text-xs text-muted-foreground mt-1">
                  Choose an algorithmic problem from the list to start coding.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: INPUT-ANALYZING MENTOR */}
      {activeTab === "mentor" && (
        <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4 max-w-3xl mx-auto">
          <div className="border-b border-border pb-3 flex flex-wrap items-start justify-between gap-2">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-sm font-bold text-foreground">Input-Analyzing Career Mentor</h2>
                <span className="text-[10px] px-2 py-0.5 rounded bg-muted text-muted-foreground font-medium">
                  Rule-based Analyzer (No LLM)
                </span>
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Ask about any skill (e.g., Python, SQL, Docker), your readiness, resume ATS, mock interview feedback, or paste a draft answer for analysis.
              </p>
            </div>
            {mentorMessages.length > 0 && (
              <button
                type="button"
                disabled={clearMentorMutation.isPending}
                onClick={() => clearMentorMutation.mutate()}
                className="inline-flex items-center gap-1 rounded-lg border border-border px-2.5 py-1 text-[11px] font-medium text-muted-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
              >
                <Trash2 className="w-3 h-3" aria-hidden="true" />
                Clear Thread
              </button>
            )}
          </div>

          {mentorError && (
            <div role="alert" className="rounded-lg border border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-950/30 p-3 text-xs text-[#B91C1C] dark:text-[#FCA5A5]">
              {mentorError}
            </div>
          )}

          {/* Chat History Feed */}
          <div className="space-y-3.5 max-h-[450px] overflow-y-auto pr-1">
            {loadingMentorHistory ? (
              <p className="text-xs text-muted-foreground py-6 text-center">Loading conversation history...</p>
            ) : mentorMessages.length === 0 ? (
              <div className="rounded-lg border border-dashed border-border bg-muted/20 p-6 text-center space-y-1.5">
                <p className="text-xs font-semibold text-foreground">No mentor messages yet</p>
                <p className="text-[11px] text-muted-foreground max-w-md mx-auto">
                  Every reply is computed dynamically from your question and your real GO StudentOS profile (Skills &amp; Gaps, Study Notes, Resume ATS, GitHub, and Interview scores).
                </p>
              </div>
            ) : (
              mentorMessages.map((item) => (
                <div
                  key={item.id}
                  className={`p-3.5 rounded-xl text-xs leading-relaxed max-w-xl ${
                    item.sender === "mentor"
                      ? "bg-muted/50 border border-border text-foreground"
                      : "bg-[#4338CA] text-white dark:bg-[#A5B4FC] dark:text-[#0F172A] ml-auto shadow-sm"
                  }`}
                >
                  <span className="text-[10px] font-bold block mb-1 uppercase tracking-wider opacity-75">
                    {item.sender === "mentor" ? "Career Mentor" : "You"}
                  </span>
                  <p className="whitespace-pre-line">{item.message}</p>

                  {item.citations && item.citations.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-border/60 space-y-1">
                      <span className="text-[10px] font-bold uppercase text-[#4338CA] dark:text-[#A5B4FC] block">
                        Grounded Signals Cited:
                      </span>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-1 text-[10px]">
                        {item.citations.map((c, i) => (
                          <div key={i} className="flex justify-between gap-2 bg-card/60 p-1 rounded border border-border/40">
                            <span className="text-muted-foreground">{c.label}:</span>
                            <span className="font-semibold text-foreground text-right">{c.value}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          {/* Chat Input */}
          <form onSubmit={handleSendMentor} className="pt-3 border-t border-border space-y-2">
            <label htmlFor="mentor-query-input" className="block text-[11px] font-semibold text-muted-foreground">
              Ask a Question or Paste a Draft Answer (Ctrl+Enter to send)
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <textarea
                id="mentor-query-input"
                rows={2}
                placeholder="e.g. 'How do I learn Docker?', 'What is my weakest readiness area?', or paste your answer to review..."
                value={mentorQuery}
                onChange={(e) => setMentorQuery(e.target.value)}
                onKeyDown={(e) => {
                  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                    e.preventDefault();
                    handleSendMentor();
                  }
                }}
                className="flex-1 bg-background border border-[#64748B] rounded-lg px-3 py-2 text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
              />
              <button
                type="submit"
                disabled={!mentorQuery.trim() || askMentorMutation.isPending}
                className="sm:self-end px-4 py-2 bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:text-[#0F172A] text-white text-xs font-semibold rounded-lg disabled:opacity-50 flex items-center justify-center gap-1.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
              >
                <Send className="w-3.5 h-3.5" aria-hidden="true" />
                {askMentorMutation.isPending ? "Analyzing..." : "Ask Mentor"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
