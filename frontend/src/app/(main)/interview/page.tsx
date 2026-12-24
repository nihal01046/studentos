"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  Bot,
  Code2,
  Sparkles,
  Send,
  Play,
  CheckCircle2,
  AlertCircle,
  Award,
  BookOpen,
  ChevronRight,
  TrendingUp,
  Cpu,
  Layers,
} from "lucide-react";

interface InterviewMessage {
  id: string;
  role: "interviewer" | "candidate";
  content: string;
  created_at: string;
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

interface MentorResponse {
  mode?: string;
  mode_notice?: string;
  advice: string;
  citations: Array<{ label: string; value: string }>;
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
  const [candidateMessage, setCandidateMessage] = useState("");
  const [interviewNotice, setInterviewNotice] = useState<string | null>(null);

  // DSA states
  const [selectedProblem, setSelectedProblem] = useState<DSAProblem | null>(null);
  const [dsaCode, setDsaCode] = useState("");
  const [dsaResult, setDsaResult] = useState<DSASubmissionResult | null>(null);
  const [dsaError, setDsaError] = useState<string | null>(null);

  // Mentor states
  const [mentorQuery, setMentorQuery] = useState("");
  const [mentorChatHistory, setMentorChatHistory] = useState<
    Array<{ sender: "user" | "mentor"; text: string; citations?: Array<{ label: string; value: string }> }>
  >([
    {
      sender: "mentor",
      text: "Deterministic Career Mentor Mode (no external LLM configured): I answer questions with rule-based templates cited strictly from your StudentOS readiness score and target role gaps.",
    },
  ]);

  // Queries
  const { data: sessions, isLoading: loadingSessions } = useQuery<InterviewSession[]>({
    queryKey: ["interviews"],
    queryFn: () => apiClient<InterviewSession[]>("/api/v1/interviews/"),
  });

  const activeSession = sessions?.[0];

  const { data: problems } = useQuery<DSAProblem[]>({
    queryKey: ["dsa-problems"],
    queryFn: () => apiClient<DSAProblem[]>("/api/v1/dsa/problems/"),
  });

  // Mutations
  const startSessionMutation = useMutation({
    mutationFn: (type: string) =>
      apiClient("/api/v1/interviews/", {
        method: "POST",
        body: JSON.stringify({ interview_type: type }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
    },
  });

  const sendMessageMutation = useMutation({
    mutationFn: ({ sessionId, content }: { sessionId: string; content: string }) =>
      apiClient(`/api/v1/interviews/${sessionId}/messages/`, {
        method: "POST",
        body: JSON.stringify({ content }),
      }),
    onSuccess: () => {
      setCandidateMessage("");
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
    },
  });

  const evaluateMutation = useMutation({
    mutationFn: (sessionId: string) =>
      apiClient(`/api/v1/interviews/${sessionId}/evaluate/`, {
        method: "POST",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      setInterviewNotice("Interview evaluated using deterministic 60% technical / 40% communication rubric.");
    },
  });

  const submitDsaMutation = useMutation({
    mutationFn: (payload: any) =>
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
    onSuccess: (data) => {
      setMentorChatHistory((prev) => [
        ...prev,
        { sender: "mentor", text: data.advice, citations: data.citations },
      ]);
      setMentorQuery("");
    },
  });

  const handleSendMentor = (e: React.FormEvent) => {
    e.preventDefault();
    if (!mentorQuery.trim()) return;
    setMentorChatHistory((prev) => [...prev, { sender: "user", text: mentorQuery }]);
    askMentorMutation.mutate(mentorQuery);
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Technical Interview Simulator &amp; Grounded Mentor
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-primary/10 text-primary">
              Deterministic Mode
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Structured rule-based prompts, deterministic 60/40 rubric scoring (no external LLM configured), and isolated DSA evaluation.
          </p>
        </div>

        {/* Tab switch */}
        <div className="flex items-center gap-1 bg-muted p-1 rounded-lg">
          <button
            onClick={() => setActiveTab("simulator")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "simulator"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Mock Interview
          </button>
          <button
            onClick={() => setActiveTab("dsa")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "dsa"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            DSA Track ({problems?.length || 0})
          </button>
          <button
            onClick={() => setActiveTab("mentor")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "mentor"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Mentor (Deterministic)
          </button>
        </div>
      </div>

      {interviewNotice && (
        <div role="status" className="rounded-lg border border-green-300 bg-green-50 dark:bg-green-950/30 p-3 text-xs text-green-800 dark:text-green-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{interviewNotice}</span>
        </div>
      )}

      {/* TAB 1: INTERVIEW SIMULATOR */}
      {activeTab === "simulator" && (
        <div className="space-y-4">
          {!activeSession ? (
            <div className="p-8 rounded-xl border border-dashed border-border bg-card text-center space-y-4">
              <Bot className="w-10 h-10 text-primary mx-auto" />
              <div>
                <h3 className="text-base font-bold text-foreground">Start a New Mock Interview</h3>
                <p className="text-xs text-muted-foreground mt-1 max-w-md mx-auto">
                  Practice answering core architectural, algorithmic, and system design questions tailored to your target role.
                </p>
              </div>

              <div className="flex flex-col sm:flex-row items-center justify-center gap-3 max-w-sm mx-auto">
                <select
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                  className="bg-background border border-border rounded-lg px-3 py-2 text-xs font-semibold text-foreground focus:ring-1 focus:ring-primary focus:outline-none w-full"
                >
                  <option value="technical">Technical Depth & Architecture</option>
                  <option value="dsa">DSA & Algorithms</option>
                  <option value="system_design">System Design & Tradeoffs</option>
                  <option value="behavioral">HR & Structured Communication</option>
                </select>

                <button
                  onClick={() => startSessionMutation.mutate(selectedType)}
                  disabled={startSessionMutation.isPending}
                  className="w-full sm:w-auto px-4 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 transition-colors whitespace-nowrap"
                >
                  Start Session
                </button>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              {/* Dialogue Transcript */}
              <div className="lg:col-span-8 space-y-4">
                <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
                  <div className="flex items-center justify-between border-b border-border pb-3">
                    <div>
                      <h3 className="text-sm font-bold text-foreground">{activeSession.title}</h3>
                      <span className="text-[10px] text-muted-foreground uppercase font-mono">
                        Status: {activeSession.status.replace("_", " ")}
                      </span>
                    </div>

                    {activeSession.status === "in_progress" && (
                      <button
                        onClick={() => evaluateMutation.mutate(activeSession.id)}
                        disabled={evaluateMutation.isPending}
                        className="px-3 py-1.5 bg-emerald-600 text-white text-xs font-semibold rounded-lg hover:bg-emerald-700 transition-colors"
                      >
                        {evaluateMutation.isPending ? "Grading..." : "Finish & Evaluate"}
                      </button>
                    )}
                  </div>

                  {/* Messages Feed */}
                  <div className="space-y-3.5 max-h-[500px] overflow-y-auto pr-1">
                    {activeSession.messages?.map((msg) => (
                      <div
                        key={msg.id}
                        className={`p-3.5 rounded-xl text-xs leading-relaxed max-w-xl ${
                          msg.role === "interviewer"
                            ? "bg-muted/50 border border-border text-foreground"
                            : "bg-primary text-primary-foreground ml-auto shadow-sm"
                        }`}
                      >
                        <span className="text-[10px] font-bold block mb-1 uppercase tracking-wider opacity-75">
                          {msg.role === "interviewer" ? "Interviewer" : "You (Candidate)"}
                        </span>
                        {msg.content}
                      </div>
                    ))}
                  </div>

                  {/* Input Form */}
                  {activeSession.status === "in_progress" && (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (!candidateMessage.trim()) return;
                        sendMessageMutation.mutate({
                          sessionId: activeSession.id,
                          content: candidateMessage,
                        });
                      }}
                      className="pt-3 border-t border-border flex gap-2"
                    >
                      <input
                        type="text"
                        placeholder="Type your technical answer explaining concepts and trade-offs..."
                        value={candidateMessage}
                        onChange={(e) => setCandidateMessage(e.target.value)}
                        className="flex-1 bg-background border border-border rounded-lg px-3 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                      />
                      <button
                        type="submit"
                        disabled={!candidateMessage.trim() || sendMessageMutation.isPending}
                        className="px-4 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 disabled:opacity-50 flex items-center gap-1.5"
                      >
                        <Send className="w-3.5 h-3.5" /> Send
                      </button>
                    </form>
                  )}
                </div>
              </div>

              {/* Rubric Evaluation Results */}
              <div className="lg:col-span-4 space-y-4">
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
                    </div>
                  ) : (
                    <div className="py-8 text-center text-xs text-muted-foreground">
                      Dialogue ongoing. Click &ldquo;Finish & Evaluate&rdquo; once you complete the questions.
                    </div>
                  )}

                  <button
                    onClick={() => startSessionMutation.mutate(selectedType)}
                    className="w-full py-2 bg-secondary text-secondary-foreground text-xs font-semibold rounded-lg hover:bg-secondary/80 transition-colors"
                  >
                    Start Another Interview
                  </button>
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
          <div className="md:col-span-5 space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
              Algorithmic Problem Track
            </h3>
            <div className="space-y-2">
              {problems?.map((prob) => {
                const isSelected = selectedProblem?.id === prob.id;
                const diffColor =
                  prob.difficulty === "easy"
                    ? "text-emerald-500 bg-emerald-500/10"
                    : prob.difficulty === "medium"
                    ? "text-amber-500 bg-amber-500/10"
                    : "text-destructive bg-destructive/10";

                return (
                  <div
                    key={prob.id}
                    onClick={() => {
                      setSelectedProblem(prob);
                      setDsaCode(prob.starter_code);
                      setDsaResult(null);
                      setDsaError(null);
                    }}
                    className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                      isSelected
                        ? "border-primary bg-primary/5 shadow-sm"
                        : "border-border bg-card hover:border-border/80"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase ${diffColor}`}>
                        {prob.difficulty}
                      </span>
                      <span className="text-[10px] text-muted-foreground">{prob.topic}</span>
                    </div>
                    <h4 className="text-xs font-bold text-foreground">{prob.title}</h4>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Problem Workspace & Code Editor */}
          <div className="md:col-span-7 space-y-4">
            {selectedProblem ? (
              <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-base font-bold text-foreground">{selectedProblem.title}</h3>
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
                  <div className="flex items-center justify-between mb-1.5">
                    <span className="text-xs font-semibold text-muted-foreground font-mono">
                      Python 3 Solution
                    </span>
                    <span className="text-[10px] text-muted-foreground font-mono">UTF-8 &bull; Linear O(N) Target</span>
                  </div>
                  <textarea
                    rows={12}
                    value={dsaCode}
                    onChange={(e) => setDsaCode(e.target.value)}
                    className="w-full bg-background border border-border rounded-lg p-3 text-xs font-mono text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                </div>

                <div className="space-y-3 pt-2 border-t border-border">
                  {dsaError && (
                    <div
                      role="alert"
                      className="rounded-lg border border-amber-300 bg-amber-50 dark:bg-amber-950/30 p-3 text-xs text-amber-900 dark:text-amber-300 flex items-start gap-2"
                    >
                      <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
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
                          ? "border-green-300 bg-green-50 dark:bg-green-950/30 text-green-800 dark:text-green-300"
                          : "border-red-300 bg-red-50 dark:bg-red-950/30 text-red-800 dark:text-red-300"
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
                      onClick={() =>
                        submitDsaMutation.mutate({
                          problem_id: selectedProblem.id,
                          code: dsaCode,
                        })
                      }
                      disabled={submitDsaMutation.isPending}
                      className="px-4 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 flex items-center gap-1.5 disabled:opacity-50"
                    >
                      <Play className="w-3.5 h-3.5" />
                      {submitDsaMutation.isPending ? "Running Sandbox..." : "Submit Solution"}
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="py-24 text-center border border-dashed border-border rounded-xl">
                <Code2 className="w-8 h-8 text-muted-foreground mx-auto mb-2" />
                <h4 className="text-sm font-semibold text-foreground">Select a Coding Challenge</h4>
                <p className="text-xs text-muted-foreground mt-1">
                  Choose an algorithmic problem from the list to start coding.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: AI MENTOR */}
      {activeTab === "mentor" && (
        <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-4 max-w-3xl mx-auto">
          <div className="border-b border-border pb-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-foreground">Deterministic Grounded Career Mentor</h3>
              <span className="text-[10px] px-2 py-0.5 rounded bg-muted text-muted-foreground font-medium">
                Rule-based (No LLM)
              </span>
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              Advice cited strictly from your evaluated skill gaps, readiness score, and target benchmarks without fabrication.
            </p>
          </div>

          {/* Chat History Feed */}
          <div className="space-y-3.5 max-h-[450px] overflow-y-auto pr-1">
            {mentorChatHistory.map((item, idx) => (
              <div
                key={idx}
                className={`p-3.5 rounded-xl text-xs leading-relaxed max-w-xl ${
                  item.sender === "mentor"
                    ? "bg-muted/50 border border-border text-foreground"
                    : "bg-primary text-primary-foreground ml-auto shadow-sm"
                }`}
              >
                <span className="text-[10px] font-bold block mb-1 uppercase tracking-wider opacity-75">
                  {item.sender === "mentor" ? "Career Mentor" : "You"}
                </span>
                <p>{item.text}</p>

                {/* Grounded Citations */}
                {item.citations && item.citations.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-border/60 space-y-1">
                    <span className="text-[10px] font-bold uppercase text-primary block">
                      Grounded Signals Cited:
                    </span>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-1 text-[10px]">
                      {item.citations.map((c, i) => (
                        <div key={i} className="flex justify-between bg-card/60 p-1 rounded border border-border/40">
                          <span className="text-muted-foreground">{c.label}:</span>
                          <span className="font-semibold text-foreground">{c.value}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Chat Input */}
          <form onSubmit={handleSendMentor} className="pt-3 border-t border-border flex gap-2">
            <input
              type="text"
              placeholder="Ask anything (e.g. 'How can I improve my placement readiness score?')..."
              value={mentorQuery}
              onChange={(e) => setMentorQuery(e.target.value)}
              className="flex-1 bg-background border border-border rounded-lg px-3 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
            />
            <button
              type="submit"
              disabled={!mentorQuery.trim() || askMentorMutation.isPending}
              className="px-4 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 disabled:opacity-50 flex items-center gap-1.5"
            >
              <Send className="w-3.5 h-3.5" /> Ask Mentor
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
