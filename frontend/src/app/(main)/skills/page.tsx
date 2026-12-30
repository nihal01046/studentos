"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  Target,
  Sparkles,
  AlertCircle,
  CheckCircle2,
  TrendingUp,
  Plus,
  Save,
  HelpCircle,
  Trash2,
  BookOpen,
  Clock,
  X,
} from "lucide-react";

const PROVENANCE_CONFIDENCE: Record<string, number> = {
  self: 0.85,
  project: 0.9,
  certificate: 0.95,
  github: 0.95,
  quiz: 1.0,
};

interface RoadmapMilestoneSummary {
  id: string;
  title: string;
  skill_name: string;
  skill_slug?: string | null;
  status: "pending" | "in_progress" | "completed";
  completed_stages?: number;
  total_stages?: number;
  progress_percent?: number;
}

interface RoadmapSummary {
  id: string;
  title: string;
  role_title: string;
  milestones: RoadmapMilestoneSummary[];
}

interface SkillItem {
  id: string | number;
  name: string;
  slug: string;
  category: string;
}

interface StudentSkill {
  id: string;
  skill: SkillItem;
  level: number;
  provenance: "self" | "project" | "quiz" | "github" | "certificate";
  last_used_at?: string;
}

interface JobRole {
  id: number;
  slug: string;
  title: string;
  family: string;
}

interface GapRequirement {
  slug: string;
  name: string;
  required_level: number;
  weight: number;
  is_core: boolean;
  effective_level: number;
  raw_level: number;
  provenance: string;
  gap_points: number;
  priority: "critical" | "high" | "medium" | "low" | "none";
  status: "weak" | "adequate" | "strong";
  match_gain: number;
  estimated_hours: number;
}

interface TopAction {
  skill_slug: string;
  skill_name: string;
  priority: string;
  gap_points: number;
  estimated_hours: number;
  reason: string;
}

interface GapAnalysis {
  match_score: number;
  match_percentage: number;
  role: { slug: string; title: string; family: string } | null;
  summary: {
    total_requirements: number;
    met: number;
    actionable_gaps: number;
    critical: number;
    high: number;
  };
  gaps: GapRequirement[];
  top_actions: TopAction[];
}

interface ReadinessData {
  score: number;
  confidence: "none" | "low" | "medium" | "high";
  explanation: string;
  disclaimer: string;
  weights_version: string;
  components: Record<
    string,
    {
      score: number;
      weight: number;
      weighted_contribution: number;
      status: "measured" | "insufficient_data";
      is_measured: boolean;
      detail: any;
    }
  >;
  strongest?: { key: string; score: number } | null;
  weakest?: { key: string; score: number } | null;
  biggest_gain?: { key: string; potential_gain_points: number } | null;
}

export default function SkillsPage() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"skills" | "gaps" | "readiness">("skills");
  const [selectedRoleSlug, setSelectedRoleSlug] = useState<string>("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Queries
  const { data: mySkills, isLoading: loadingSkills } = useQuery<StudentSkill[]>({
    queryKey: ["student-skills"],
    queryFn: () => apiClient<StudentSkill[]>("/api/v1/skills/mine/"),
  });

  const { data: refSkills = [] } = useQuery<SkillItem[]>({
    queryKey: ["ref-skills"],
    queryFn: async () => {
      try {
        const res = await apiClient<SkillItem[] | { skills: SkillItem[] }>("/api/v1/careers/skills/");
        const list = Array.isArray(res) ? res : (res?.skills ?? []);
        if (list.length > 0) return list;
      } catch {
        // Fallback to reference curated list if full catalog endpoint is unavailable
      }
      const fallback = await apiClient<SkillItem[] | { skills: SkillItem[] }>(
        "/api/v1/profile/reference/skills/"
      );
      return Array.isArray(fallback) ? fallback : (fallback?.skills ?? []);
    },
  });

  const { data: jobRoles = [] } = useQuery<JobRole[]>({
    queryKey: ["job-roles"],
    queryFn: () => apiClient<JobRole[]>("/api/v1/careers/roles/"),
  });

  const { data: gapAnalysis, isLoading: loadingGaps } = useQuery<GapAnalysis>({
    queryKey: ["gaps", selectedRoleSlug],
    queryFn: () =>
      apiClient<GapAnalysis>(
        selectedRoleSlug ? `/api/v1/careers/gaps/?role=${selectedRoleSlug}` : "/api/v1/careers/gaps/"
      ),
  });

  const { data: readiness } = useQuery<ReadinessData>({
    queryKey: ["readiness"],
    queryFn: () => apiClient<ReadinessData>("/api/v1/readiness/"),
  });

  const { data: roadmap } = useQuery<RoadmapSummary>({
    queryKey: ["roadmap"],
    queryFn: () => apiClient<RoadmapSummary>("/api/v1/roadmap/"),
  });

  const roadmapMilestones = roadmap?.milestones ?? [];
  const milestoneBySkillSlug = new Map<string, RoadmapMilestoneSummary>();
  for (const m of roadmapMilestones) {
    if (m.skill_slug) {
      milestoneBySkillSlug.set(m.skill_slug, m);
    }
  }
  const completedRoadmapMilestones = roadmapMilestones.filter(
    (m) => m.status === "completed"
  ).length;

  // Local state for skill edits and quick-add form
  const [editSkills, setEditSkills] = useState<
    Record<string, { level: number; provenance: StudentSkill["provenance"] }>
  >({});
  const [newSkillSlug, setNewSkillSlug] = useState("");
  const [newSkillLevel, setNewSkillLevel] = useState(50);
  const [newSkillProvenance, setNewSkillProvenance] =
    useState<StudentSkill["provenance"]>("self");

  // Timed Skill Quiz Modal state
  interface QuizQuestion {
    index: number;
    prompt: string;
    options: string[];
  }
  interface QuizPayload {
    skill_slug: string;
    skill_name: string;
    time_limit_seconds: number;
    pass_threshold_percent: number;
    quiz_token: string;
    questions: QuizQuestion[];
  }
  interface QuizSubmitResult {
    skill_slug: string;
    skill_name: string;
    correct_count: number;
    total_questions: number;
    score: number;
    passed: boolean;
    pass_threshold_percent: number;
    results: Array<{
      question_index: number;
      correct: boolean;
      expected_index: number;
      selected_index: number;
      explanation: string;
    }>;
  }
  const [activeQuiz, setActiveQuiz] = useState<QuizPayload | null>(null);
  const [quizLoading, setQuizLoading] = useState(false);
  const [quizError, setQuizError] = useState<string | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<number, number>>({});
  const [quizRemainingSec, setQuizRemainingSec] = useState(0);
  const [quizSubmitting, setQuizSubmitting] = useState(false);
  const [quizResult, setQuizResult] = useState<QuizSubmitResult | null>(null);

  useEffect(() => {
    if (!activeQuiz && !quizLoading) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setActiveQuiz(null);
        setQuizLoading(false);
        setQuizResult(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeQuiz, quizLoading]);

  useEffect(() => {
    if (!activeQuiz || quizResult || quizRemainingSec <= 0) return;
    const timer = window.setInterval(() => {
      setQuizRemainingSec((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [activeQuiz, quizResult, quizRemainingSec]);

  const openSkillQuiz = async (slug: string) => {
    setQuizLoading(true);
    setQuizError(null);
    setQuizResult(null);
    setQuizAnswers({});
    setActiveQuiz(null);
    try {
      const q = await apiClient<QuizPayload>(`/api/v1/skills/quiz/${encodeURIComponent(slug)}/`);
      setActiveQuiz(q);
      setQuizRemainingSec(q.time_limit_seconds || 900);
    } catch (err: any) {
      setQuizError(err?.error?.message || "Unable to load verification quiz.");
    } finally {
      setQuizLoading(false);
    }
  };

  const submitSkillQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeQuiz) return;
    const orderedAnswers = activeQuiz.questions.map((q) => quizAnswers[q.index] ?? -1);
    if (orderedAnswers.some((a) => a < 0)) {
      setQuizError("Select an answer for every question before submitting.");
      return;
    }
    setQuizSubmitting(true);
    setQuizError(null);
    try {
      const res = await apiClient<QuizSubmitResult>(
        `/api/v1/skills/quiz/${encodeURIComponent(activeQuiz.skill_slug)}/submit/`,
        {
          method: "POST",
          body: JSON.stringify({
            quiz_token: activeQuiz.quiz_token,
            answers: orderedAnswers,
          }),
        }
      );
      setQuizResult(res);
      if (res.passed) {
        setStatusMessage(
          `Verified ${res.skill_name} via timed quiz (${res.score}% — provenance upgraded to Quiz Verified).`
        );
        invalidateCareerQueries();
      }
    } catch (err: any) {
      setQuizError(err?.error?.message || "Failed to grade skill quiz.");
    } finally {
      setQuizSubmitting(false);
    }
  };

  const invalidateCareerQueries = () => {
    queryClient.invalidateQueries({ queryKey: ["student-skills"] });
    queryClient.invalidateQueries({ queryKey: ["gaps"] });
    queryClient.invalidateQueries({ queryKey: ["gap-summary"] });
    queryClient.invalidateQueries({ queryKey: ["readiness"] });
    queryClient.invalidateQueries({ queryKey: ["daily-actions"] });
    queryClient.invalidateQueries({ queryKey: ["roadmap"] });
  };

  const updateSkillsMutation = useMutation({
    mutationFn: (skillsPayload: Array<{ skill_slug: string; level: number; provenance: string }>) =>
      apiClient("/api/v1/skills/mine/", {
        method: "PUT",
        body: JSON.stringify({ skills: skillsPayload }),
      }),
    onSuccess: () => {
      setErrorMessage(null);
      setStatusMessage("Skills updated and skill gaps recalculated.");
      setNewSkillSlug("");
      setNewSkillLevel(50);
      setNewSkillProvenance("self");
      setEditSkills({});
      invalidateCareerQueries();
    },
    onError: (err: any) => {
      setStatusMessage(null);
      setErrorMessage(err?.error?.message || "Failed to update skills.");
    },
  });

  const deleteSkillMutation = useMutation({
    mutationFn: (slug: string) =>
      apiClient(`/api/v1/skills/mine/${encodeURIComponent(slug)}/`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      setErrorMessage(null);
      setStatusMessage("Skill removed and gap analysis updated.");
      invalidateCareerQueries();
    },
    onError: (err: any) => {
      setStatusMessage(null);
      setErrorMessage(err?.error?.message || "Failed to remove skill.");
    },
  });

  const setGoalMutation = useMutation({
    mutationFn: (roleSlug: string) =>
      apiClient("/api/v1/careers/goal/", {
        method: "PUT",
        body: JSON.stringify({ role_slug: roleSlug }),
      }),
    onSuccess: () => {
      setErrorMessage(null);
      setStatusMessage("Primary target career role updated.");
      invalidateCareerQueries();
      queryClient.invalidateQueries({ queryKey: ["profile"] });
    },
    onError: (err: any) => {
      setStatusMessage(null);
      setErrorMessage(err?.error?.message || "Failed to update target career role.");
    },
  });

  const snapshotMutation = useMutation({
    mutationFn: () =>
      apiClient("/api/v1/readiness/snapshot/", {
        method: "POST",
      }),
    onSuccess: () => {
      setErrorMessage(null);
      setStatusMessage("Today's readiness snapshot saved successfully.");
      queryClient.invalidateQueries({ queryKey: ["readiness-history"] });
    },
    onError: (err: any) => {
      setStatusMessage(null);
      setErrorMessage(err?.error?.message || "Failed to record readiness snapshot.");
    },
  });

  const handleLevelChange = (
    slug: string,
    level: number,
    fallbackProv: StudentSkill["provenance"]
  ) => {
    setEditSkills((prev) => ({
      ...prev,
      [slug]: {
        level,
        provenance: prev[slug]?.provenance || fallbackProv || "self",
      },
    }));
  };

  const handleProvenanceChange = (
    slug: string,
    provenance: StudentSkill["provenance"],
    fallbackLevel: number
  ) => {
    setEditSkills((prev) => ({
      ...prev,
      [slug]: {
        level: prev[slug]?.level ?? fallbackLevel,
        provenance,
      },
    }));
  };

  const handleSaveAllSkills = () => {
    const currentList = mySkills || [];
    const bySlug = new Map<string, { skill_slug: string; level: number; provenance: string }>();

    for (const s of currentList) {
      const edit = editSkills[s.skill.slug];
      bySlug.set(s.skill.slug, {
        skill_slug: s.skill.slug,
        level: edit !== undefined ? edit.level : s.level,
        provenance: edit?.provenance || s.provenance,
      });
    }

    if (newSkillSlug && !bySlug.has(newSkillSlug)) {
      bySlug.set(newSkillSlug, {
        skill_slug: newSkillSlug,
        level: newSkillLevel,
        provenance: newSkillProvenance,
      });
    }

    const payload = Array.from(bySlug.values());
    if (payload.length === 0) return;

    updateSkillsMutation.mutate(payload);
  };

  const availableRefSkills = Array.isArray(refSkills)
    ? refSkills.filter((r) => !mySkills?.some((m) => m.skill.slug === r.slug))
    : [];

  const readinessScore = readiness?.score ?? 50;

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Banner / Heading */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Skills, Gaps & Job Readiness
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Every number is computed from verified formulas. No guessed percentages, no fake scores.
          </p>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center gap-1 bg-muted p-1 rounded-lg">
          <button
            type="button"
            onClick={() => setActiveTab("skills")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "skills"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            My Skills ({mySkills?.length || 0})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("gaps")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "gaps"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Skill Gaps Matrix
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("readiness")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "readiness"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Readiness ({readinessScore}/100)
          </button>
        </div>
      </div>

      {statusMessage && (
        <div
          role="status"
          className="p-3.5 text-xs text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 rounded-lg flex items-center gap-2"
        >
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {errorMessage && (
        <div
          role="alert"
          className="p-3.5 text-xs text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 rounded-lg flex items-center gap-2"
        >
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {roadmapMilestones.length > 0 && (
        <div className="rounded-xl border border-indigo-200 dark:border-indigo-900/60 bg-indigo-50/70 dark:bg-indigo-950/30 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-xs text-foreground min-w-0">
            <BookOpen className="w-4 h-4 shrink-0 text-[#4338CA] dark:text-[#A5B4FC]" aria-hidden="true" />
            <span>
              Career Roadmap Sync:{" "}
              <strong>
                {completedRoadmapMilestones}/{roadmapMilestones.length}
              </strong>{" "}
              milestones completed &bull; Study-note progress updates your skills &amp; gaps automatically.
            </span>
          </div>
          <Link
            href="/roadmap"
            className="text-xs font-semibold text-[#4338CA] dark:text-[#A5B4FC] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] rounded px-1"
          >
            Open Career Roadmap
          </Link>
        </div>
      )}

      {/* TAB 1: MY SKILLS */}
      {activeTab === "skills" && (
        <div className="space-y-6">
          <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-4">
              <div>
                <h2 className="text-base font-semibold text-foreground">Declared Competencies</h2>
                <p className="text-xs text-muted-foreground">
                  Self-reported skills carry an 85% provenance confidence factor. Quiz and verified evidence count at 100%.
                </p>
              </div>
              <button
                type="button"
                onClick={handleSaveAllSkills}
                disabled={updateSkillsMutation.isPending || ((mySkills?.length || 0) === 0 && !newSkillSlug)}
                className="flex items-center gap-2 px-4 py-2 bg-primary text-primary-foreground text-xs font-medium rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50"
              >
                <Save className="w-4 h-4" />
                {updateSkillsMutation.isPending ? "Saving..." : "Save Changes"}
              </button>
            </div>

            {loadingSkills ? (
              <div className="py-8 text-center text-sm text-muted-foreground">Loading skills...</div>
            ) : mySkills && mySkills.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {mySkills.map((s) => {
                  const currentLevel = editSkills[s.skill.slug]?.level ?? s.level;
                  const currentProv = editSkills[s.skill.slug]?.provenance ?? s.provenance;
                  const discount = PROVENANCE_CONFIDENCE[currentProv] ?? 0.85;
                  const effective = Math.round(currentLevel * discount);
                  const linkedMilestone = milestoneBySkillSlug.get(s.skill.slug);

                  return (
                    <div
                      key={s.id}
                      className="p-4 rounded-lg border border-border bg-background/50 hover:border-primary/40 transition-colors"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <div>
                          <span className="font-semibold text-sm text-foreground">{s.skill.name}</span>
                          <span className="ml-2 text-[10px] px-2 py-0.5 rounded-full bg-muted text-muted-foreground capitalize">
                            {s.skill.category}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          <div className="text-right">
                            <span className="text-xs font-bold text-foreground">{currentLevel}%</span>
                            {discount < 1.0 && (
                              <span className="text-[10px] text-muted-foreground block">
                                Eff: {effective}% ({Math.round(discount * 100)}% {currentProv})
                              </span>
                            )}
                          </div>
                          <button
                            type="button"
                            onClick={() => void openSkillQuiz(s.skill.slug)}
                            aria-label={`Verify ${s.skill.name} via quiz`}
                            className="px-2 py-1 rounded-md border border-[#4338CA]/40 text-[#4338CA] dark:text-[#A5B4FC] hover:bg-indigo-50 dark:hover:bg-indigo-950/30 text-[11px] font-semibold transition-colors"
                          >
                            Verify Quiz
                          </button>
                          <button
                            type="button"
                            onClick={() => deleteSkillMutation.mutate(s.skill.slug)}
                            disabled={deleteSkillMutation.isPending}
                            aria-label={`Remove ${s.skill.name}`}
                            title={`Remove ${s.skill.name}`}
                            className="p-1.5 rounded-md text-muted-foreground hover:text-destructive hover:bg-destructive/10 transition-colors disabled:opacity-50"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>

                      {/* Slider */}
                      <label htmlFor={`skill-level-${s.skill.slug}`} className="sr-only">
                        {s.skill.name} proficiency level
                      </label>
                      <input
                        id={`skill-level-${s.skill.slug}`}
                        type="range"
                        min="0"
                        max="100"
                        value={currentLevel}
                        onChange={(e) =>
                          handleLevelChange(s.skill.slug, parseInt(e.target.value, 10), s.provenance)
                        }
                        className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                      />

                      <div className="flex items-center justify-between text-[11px] text-muted-foreground mt-2 gap-2">
                        <div className="flex items-center gap-1.5">
                          <label htmlFor={`prov-${s.skill.slug}`}>Provenance:</label>
                          <select
                            id={`prov-${s.skill.slug}`}
                            value={currentProv}
                            onChange={(e) =>
                              handleProvenanceChange(
                                s.skill.slug,
                                e.target.value as StudentSkill["provenance"],
                                s.level
                              )
                            }
                            className="bg-background border border-border rounded px-1.5 py-0.5 text-[11px] text-foreground capitalize focus:ring-1 focus:ring-primary focus:outline-none"
                          >
                            <option value="self">Self Reported</option>
                            <option value="project">Project Evidence</option>
                            <option value="quiz">Quiz Verified</option>
                            <option value="github">GitHub Analyzed</option>
                            <option value="certificate">Certificate Verified</option>
                          </select>
                        </div>
                        <span>0% = None &bull; 100% = Expert</span>
                      </div>

                      {linkedMilestone && (
                        <div className="mt-2.5 pt-2 border-t border-border/60 flex items-center justify-between gap-2 text-[11px]">
                          <span className="text-muted-foreground">
                            Roadmap Progress:{" "}
                            <strong
                              className={
                                linkedMilestone.status === "completed"
                                  ? "text-[#166534] dark:text-[#4ADE80]"
                                  : "text-[#4338CA] dark:text-[#A5B4FC]"
                              }
                            >
                              {linkedMilestone.status === "completed"
                                ? "Completed"
                                : linkedMilestone.status === "in_progress"
                                ? "In Progress"
                                : "Pending"}
                            </strong>
                            {linkedMilestone.total_stages ? (
                              <>
                                {" "}
                                ({linkedMilestone.completed_stages ?? 0}/{linkedMilestone.total_stages} sections)
                              </>
                            ) : null}
                          </span>
                          <Link
                            href="/roadmap"
                            className="font-semibold text-[#4338CA] dark:text-[#A5B4FC] hover:underline"
                          >
                            View Notes
                          </Link>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="p-8 text-center border border-dashed border-border rounded-xl">
                <Target className="w-8 h-8 text-muted-foreground mx-auto mb-2" />
                <h3 className="text-sm font-semibold text-foreground">No Skills Added Yet</h3>
                <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
                  Add the programming languages, frameworks, and databases you work with to compute your skill gap matrix.
                </p>
              </div>
            )}

            {/* Quick Add Skill Form */}
            <div className="mt-6 pt-5 border-t border-border grid grid-cols-1 sm:grid-cols-12 gap-3 items-end">
              <div className="sm:col-span-5">
                <label
                  htmlFor="add-skill-select"
                  className="text-xs font-semibold text-foreground block mb-1"
                >
                  Add from Reference Catalog ({availableRefSkills.length} available)
                </label>
                <select
                  id="add-skill-select"
                  value={newSkillSlug}
                  onChange={(e) => setNewSkillSlug(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                >
                  <option value="">Select a skill to add...</option>
                  {availableRefSkills.map((r) => (
                    <option key={r.slug} value={r.slug}>
                      {r.name} ({r.category})
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-3">
                <label
                  htmlFor="add-skill-level"
                  className="text-xs font-semibold text-foreground block mb-1"
                >
                  Level ({newSkillLevel}%)
                </label>
                <input
                  id="add-skill-level"
                  type="range"
                  min="0"
                  max="100"
                  value={newSkillLevel}
                  onChange={(e) => setNewSkillLevel(parseInt(e.target.value, 10))}
                  className="w-full accent-primary h-2 bg-muted rounded-lg cursor-pointer my-2"
                />
              </div>

              <div className="sm:col-span-2">
                <label
                  htmlFor="add-skill-prov"
                  className="text-xs font-semibold text-foreground block mb-1"
                >
                  Source
                </label>
                <select
                  id="add-skill-prov"
                  value={newSkillProvenance}
                  onChange={(e) =>
                    setNewSkillProvenance(e.target.value as StudentSkill["provenance"])
                  }
                  className="w-full bg-background border border-border rounded-lg px-2.5 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                >
                  <option value="self">Self</option>
                  <option value="project">Project</option>
                  <option value="quiz">Quiz</option>
                  <option value="github">GitHub</option>
                  <option value="certificate">Certificate</option>
                </select>
              </div>

              <div className="sm:col-span-2">
                <button
                  type="button"
                  onClick={handleSaveAllSkills}
                  disabled={!newSkillSlug || updateSkillsMutation.isPending}
                  className="w-full px-4 py-2 bg-secondary text-secondary-foreground text-xs font-medium rounded-lg hover:bg-secondary/80 transition-colors disabled:opacity-50 flex items-center justify-center gap-1.5"
                >
                  <Plus className="w-4 h-4" /> Add Skill
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: SKILL GAPS MATRIX */}
      {activeTab === "gaps" && (
        <div className="space-y-6">
          {/* Target Role Selector & Match Card */}
          <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <label
                  htmlFor="target-role-select"
                  className="text-[11px] font-semibold tracking-wider text-muted-foreground uppercase block"
                >
                  Target Career Role
                </label>
                <div className="flex items-center gap-3 mt-1">
                  <select
                    id="target-role-select"
                    value={selectedRoleSlug || gapAnalysis?.role?.slug || ""}
                    onChange={(e) => {
                      const slug = e.target.value;
                      setSelectedRoleSlug(slug);
                      if (slug) {
                        setGoalMutation.mutate(slug);
                      }
                    }}
                    className="bg-background border border-border rounded-lg px-3 py-1.5 text-sm font-semibold text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  >
                    <option value="">Select Target Role...</option>
                    {jobRoles.map((r) => (
                      <option key={r.slug} value={r.slug}>
                        {r.title} ({r.family})
                      </option>
                    ))}
                  </select>
                  {setGoalMutation.isPending && (
                    <span className="text-xs text-muted-foreground">Updating primary goal...</span>
                  )}
                </div>
              </div>

              {/* Match Score Display */}
              <div className="flex items-center gap-4 bg-muted/50 border border-border px-4 py-3 rounded-xl">
                <div>
                  <span className="text-xs text-muted-foreground block">Role Match</span>
                  <span className="text-2xl font-black text-foreground">
                    {gapAnalysis ? gapAnalysis.match_score : 0}%
                  </span>
                </div>
                <div className="h-8 w-px bg-border" />
                <div className="text-xs space-y-0.5">
                  <div>
                    <span className="text-destructive font-bold">
                      {gapAnalysis?.summary?.critical || 0}
                    </span>{" "}
                    Critical gaps
                  </div>
                  <div>
                    <span className="text-amber-500 font-bold">
                      {gapAnalysis?.summary?.high || 0}
                    </span>{" "}
                    High priority
                  </div>
                </div>
              </div>
            </div>

            {loadingGaps && (
              <div className="mt-4 text-xs text-muted-foreground">Computing skill gap matrix...</div>
            )}

            {/* Top 3 Prioritized Actions */}
            {gapAnalysis?.top_actions && gapAnalysis.top_actions.length > 0 && (
              <div className="mt-6 pt-5 border-t border-border">
                <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-3 flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-primary" />
                  Top 3 Prioritized Next Actions
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  {gapAnalysis.top_actions.map((action, idx) => (
                    <div
                      key={action.skill_slug}
                      className="p-3.5 rounded-lg border border-border bg-background/50 flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between mb-1.5">
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider bg-destructive/15 text-destructive">
                            #{idx + 1} {action.priority}
                          </span>
                          <span className="text-[11px] text-muted-foreground font-mono">
                            ~{action.estimated_hours}h est.
                          </span>
                        </div>
                        <h4 className="text-sm font-bold text-foreground">{action.skill_name}</h4>
                        <p className="text-xs text-muted-foreground mt-1.5 leading-relaxed">
                          {action.reason}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Full Requirements Matrix Table */}
          <div className="bg-card border border-border rounded-xl overflow-hidden shadow-sm">
            <div className="px-5 py-3.5 border-b border-border bg-muted/20">
              <h3 className="text-sm font-semibold text-foreground">Complete Skill Matrix for Target Role</h3>
              <p className="text-xs text-muted-foreground mt-0.5">
                Every requirement is listed below. Met requirements are retained with &ldquo;strong&rdquo; status.
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-muted/40 text-muted-foreground uppercase text-[10px] font-semibold border-b border-border">
                  <tr>
                    <th className="py-2.5 px-4">Skill</th>
                    <th className="py-2.5 px-4">Required</th>
                    <th className="py-2.5 px-4">Demonstrated</th>
                    <th className="py-2.5 px-4">Gap</th>
                    <th className="py-2.5 px-4">Priority</th>
                    <th className="py-2.5 px-4">Match Gain</th>
                    <th className="py-2.5 px-4">Roadmap Progress</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {gapAnalysis?.gaps && gapAnalysis.gaps.length > 0 ? (
                    gapAnalysis.gaps.map((g) => {
                      const priorityColor =
                        g.priority === "critical"
                          ? "text-destructive bg-destructive/10"
                          : g.priority === "high"
                          ? "text-amber-500 bg-amber-500/10"
                          : g.priority === "medium"
                          ? "text-yellow-600 bg-yellow-600/10"
                          : g.priority === "low"
                          ? "text-blue-500 bg-blue-500/10"
                          : "text-emerald-500 bg-emerald-500/10";
                      const linkedMilestone = milestoneBySkillSlug.get(g.slug);

                      return (
                        <tr key={g.slug} className="hover:bg-muted/20 transition-colors">
                          <td className="py-3 px-4 font-semibold text-foreground">
                            {g.name}
                            {g.is_core && (
                              <span className="ml-1.5 text-[9px] px-1.5 py-0.2 rounded bg-muted text-muted-foreground font-normal">
                                Core
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-4 font-mono">{g.required_level}%</td>
                          <td className="py-3 px-4 font-mono">
                            {g.effective_level}%
                            {g.provenance !== "none" && (
                              <span className="text-[10px] text-muted-foreground ml-1">
                                ({g.provenance})
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-4 font-mono text-muted-foreground">
                            {g.gap_points > 0 ? `-${g.gap_points} pts` : "None"}
                          </td>
                          <td className="py-3 px-4">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${priorityColor}`}
                            >
                              {g.priority}
                            </span>
                          </td>
                          <td className="py-3 px-4 font-mono font-medium text-foreground">
                            +{g.match_gain}%
                          </td>
                          <td className="py-3 px-4">
                            {linkedMilestone ? (
                              <Link
                                href="/roadmap"
                                className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold border ${
                                  linkedMilestone.status === "completed"
                                    ? "border-green-300 dark:border-green-800 bg-green-50 dark:bg-green-950/40 text-[#166534] dark:text-[#4ADE80]"
                                    : linkedMilestone.status === "in_progress"
                                    ? "border-indigo-200 dark:border-indigo-800 bg-indigo-50 dark:bg-indigo-950/40 text-[#4338CA] dark:text-[#A5B4FC]"
                                    : "border-border bg-muted text-muted-foreground"
                                }`}
                              >
                                {linkedMilestone.status === "completed"
                                  ? `Completed (${linkedMilestone.completed_stages ?? 4}/${linkedMilestone.total_stages ?? 4})`
                                  : `${linkedMilestone.completed_stages ?? 0}/${linkedMilestone.total_stages ?? 4} notes (${linkedMilestone.progress_percent ?? 0}%)`}
                              </Link>
                            ) : (
                              <span className="text-muted-foreground">Not in active roadmap</span>
                            )}
                          </td>
                        </tr>
                      );
                    })
                  ) : (
                    <tr>
                      <td colSpan={7} className="py-8 text-center text-muted-foreground">
                        Select a career role to display its required skill matrix.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: READINESS BREAKDOWN */}
      {activeTab === "readiness" && (
        <div className="space-y-6">
          {/* Header Score Card */}
          <div className="bg-card border border-border rounded-xl p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Job Readiness Signal
                </span>
                <span
                  className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${
                    readiness?.confidence === "high"
                      ? "bg-emerald-500/15 text-emerald-500"
                      : readiness?.confidence === "medium"
                      ? "bg-blue-500/15 text-blue-500"
                      : readiness?.confidence === "low"
                      ? "bg-amber-500/15 text-amber-500"
                      : "bg-muted text-muted-foreground"
                  }`}
                >
                  Confidence: {readiness?.confidence || "none"}
                </span>
              </div>
              <div className="flex items-baseline gap-2">
                <span className="text-4xl font-black text-foreground">{readinessScore}</span>
                <span className="text-muted-foreground font-semibold">/100</span>
              </div>
              <p className="text-xs text-muted-foreground max-w-xl leading-relaxed">
                {readiness?.explanation}
              </p>
            </div>

            <div className="flex flex-col gap-2">
              <button
                type="button"
                onClick={() => snapshotMutation.mutate()}
                disabled={snapshotMutation.isPending}
                className="px-4 py-2.5 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
              >
                <TrendingUp className="w-4 h-4" />
                {snapshotMutation.isPending ? "Recording..." : "Record Daily Snapshot"}
              </button>
              <span className="text-[10px] text-muted-foreground text-center font-mono">
                Idempotent upsert &bull; UTC Date
              </span>
            </div>
          </div>

          {/* Honesty Callout */}
          <div className="p-4 rounded-xl border border-border bg-muted/30 text-xs text-muted-foreground flex items-start gap-3">
            <HelpCircle className="w-4 h-4 text-primary shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong>Honesty standard:</strong> Unmeasured components score a neutral 50/100 prior with status{" "}
              <code>insufficient_data</code>. We never penalize students with 0/100 for modules not yet started or uploaded.
            </p>
          </div>

          {/* Component Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {readiness?.components &&
              Object.entries(readiness.components).map(([key, comp]) => {
                const formattedKey = key
                  .split("_")
                  .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
                  .join(" ");

                return (
                  <div
                    key={key}
                    className="p-4 rounded-xl border border-border bg-card shadow-sm flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-xs font-bold text-foreground">{formattedKey}</span>
                        <span className="text-[10px] text-muted-foreground font-mono">
                          Wt: {comp.weight}%
                        </span>
                      </div>
                      <div className="flex items-baseline gap-1.5 my-2">
                        <span className="text-2xl font-black text-foreground">{comp.score}</span>
                        <span className="text-[11px] text-muted-foreground">/100</span>
                        <span
                          className={`ml-auto text-[9px] px-1.5 py-0.5 rounded font-bold uppercase tracking-wider ${
                            comp.is_measured
                              ? "bg-emerald-500/15 text-emerald-500"
                              : "bg-muted text-muted-foreground"
                          }`}
                        >
                          {comp.status}
                        </span>
                      </div>
                      <p className="text-[11px] text-muted-foreground leading-snug">
                        {comp.detail?.reason ||
                          comp.detail?.target_role ||
                          "Measured from verified inputs."}
                      </p>
                    </div>

                    <div className="mt-3 pt-2.5 border-t border-border/60 text-[10px] text-muted-foreground flex justify-between font-mono">
                      <span>Contribution</span>
                      <span className="font-semibold text-foreground">
                        +{(comp.weighted_contribution ?? 0).toFixed(1)} pts
                      </span>
                    </div>
                  </div>
                );
              })}
          </div>

          {/* Drivers & Disclaimer */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="p-4 rounded-xl border border-border bg-card">
              <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Strongest Component
              </span>
              <div className="mt-2 text-sm font-bold text-foreground">
                {readiness?.strongest ? (
                  <span className="capitalize">
                    {readiness.strongest.key.replace("_", " ")} ({readiness.strongest.score}%)
                  </span>
                ) : (
                  <span className="text-muted-foreground">None measured yet</span>
                )}
              </div>
            </div>

            <div className="p-4 rounded-xl border border-border bg-card">
              <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Weakest Component
              </span>
              <div className="mt-2 text-sm font-bold text-foreground">
                {readiness?.weakest ? (
                  <span className="capitalize">
                    {readiness.weakest.key.replace("_", " ")} ({readiness.weakest.score}%)
                  </span>
                ) : (
                  <span className="text-muted-foreground">None measured yet</span>
                )}
              </div>
            </div>

            <div className="p-4 rounded-xl border border-border bg-card">
              <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Biggest Gain Opportunity
              </span>
              <div className="mt-2 text-sm font-bold text-foreground">
                {readiness?.biggest_gain ? (
                  <span className="capitalize">
                    {readiness.biggest_gain.key.replace("_", " ")} (+{readiness.biggest_gain.potential_gain_points} pts)
                  </span>
                ) : (
                  <span className="text-muted-foreground">N/A</span>
                )}
              </div>
            </div>
          </div>

          <div className="text-[11px] text-muted-foreground text-center border-t border-border pt-4">
            {readiness?.disclaimer}
          </div>
        </div>
      )}

      {/* Timed Skill Quiz Verification Modal */}
      {(quizLoading || activeQuiz) && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="skill-quiz-title"
          className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={(e) => {
            if (e.target === e.currentTarget) {
              setActiveQuiz(null);
              setQuizLoading(false);
              setQuizResult(null);
            }
          }}
        >
          <div className="bg-card text-card-foreground border border-border rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-3 border-b border-border pb-3">
              <div>
                <h3 id="skill-quiz-title" className="text-lg font-bold">
                  {activeQuiz ? `${activeQuiz.skill_name} Verification Quiz` : "Loading Verification Quiz..."}
                </h3>
                {activeQuiz && (
                  <p className="text-xs text-muted-foreground mt-0.5 flex items-center gap-2">
                    <span>Pass score: {activeQuiz.pass_threshold_percent}% awards 100% Quiz Provenance</span>
                    <span className="inline-flex items-center gap-1 font-mono font-semibold text-foreground">
                      <Clock className="w-3.5 h-3.5 text-primary" />
                      {Math.floor(quizRemainingSec / 60)}:{String(quizRemainingSec % 60).padStart(2, "0")}
                    </span>
                  </p>
                )}
              </div>
              <button
                type="button"
                aria-label="Close skill quiz dialog"
                onClick={() => {
                  setActiveQuiz(null);
                  setQuizLoading(false);
                  setQuizResult(null);
                }}
                className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {quizError && (
              <div
                role="alert"
                className="rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 p-3 text-xs text-red-800 dark:text-red-300"
              >
                {quizError}
              </div>
            )}

            {quizLoading ? (
              <p className="text-sm text-muted-foreground py-6 text-center">Generating signed quiz...</p>
            ) : activeQuiz && quizResult ? (
              <div className="space-y-4">
                <div
                  role="status"
                  className={`rounded-lg border p-4 text-sm ${
                    quizResult.passed
                      ? "border-green-300 bg-green-50 dark:bg-green-950/30 text-green-800 dark:text-green-300"
                      : "border-amber-300 bg-amber-50 dark:bg-amber-950/30 text-amber-900 dark:text-amber-300"
                  }`}
                >
                  <p className="font-bold">
                    {quizResult.passed ? "Quiz Passed — Provenance Verified!" : "Not Yet Passed"} ({quizResult.score}% ·{" "}
                    {quizResult.correct_count}/{quizResult.total_questions} correct)
                  </p>
                  <p className="text-xs mt-1">
                    {quizResult.passed
                      ? `Updated ${quizResult.skill_name} to ${quizResult.score}% with verified Quiz provenance.`
                      : `Review the curriculum study notes and try again cleanly (${quizResult.pass_threshold_percent}% required).`}
                  </p>
                </div>

                <div className="space-y-2.5">
                  {activeQuiz.questions.map((q) => {
                    const r = quizResult.results.find((x) => x.question_index === q.index);
                    return (
                      <div key={q.index} className="rounded-lg border border-border p-3 text-xs space-y-1">
                        <p className="font-semibold text-foreground">
                          Q{q.index + 1}. {q.prompt}
                        </p>
                        <p className={r?.correct ? "text-green-700 dark:text-green-400 font-medium" : "text-red-700 dark:text-red-400 font-medium"}>
                          {r?.correct ? "Correct" : `Incorrect — Correct option: ${q.options[r?.expected_index ?? 0]}`}
                        </p>
                        {r?.explanation && <p className="text-muted-foreground">{r.explanation}</p>}
                      </div>
                    );
                  })}
                </div>

                <div className="flex justify-end gap-2">
                  {!quizResult.passed && (
                    <button
                      type="button"
                      onClick={() => void openSkillQuiz(activeQuiz.skill_slug)}
                      className="px-3.5 py-2 rounded-lg border border-border text-xs font-semibold hover:bg-muted"
                    >
                      Retake Quiz
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setActiveQuiz(null);
                      setQuizResult(null);
                    }}
                    className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-xs font-semibold hover:opacity-90"
                  >
                    Done
                  </button>
                </div>
              </div>
            ) : activeQuiz ? (
              <form onSubmit={submitSkillQuiz} className="space-y-4">
                {activeQuiz.questions.map((q) => (
                  <fieldset key={q.index} className="rounded-lg border border-border p-3.5 space-y-2">
                    <legend className="text-xs font-semibold text-foreground px-1">
                      {q.index + 1}. {q.prompt}
                    </legend>
                    <div className="space-y-1.5">
                      {q.options.map((opt, optIdx) => (
                        <label
                          key={optIdx}
                          className="flex items-start gap-2 text-xs cursor-pointer rounded p-1.5 hover:bg-muted/60"
                        >
                          <input
                            type="radio"
                            name={`quiz-q-${q.index}`}
                            checked={quizAnswers[q.index] === optIdx}
                            onChange={() =>
                              setQuizAnswers((prev) => ({ ...prev, [q.index]: optIdx }))
                            }
                            className="mt-0.5 text-primary focus-visible:ring-2 focus-visible:ring-primary"
                          />
                          <span>{opt}</span>
                        </label>
                      ))}
                    </div>
                  </fieldset>
                ))}

                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => {
                      setActiveQuiz(null);
                      setQuizResult(null);
                    }}
                    className="px-3.5 py-2 rounded-lg border border-border text-xs font-medium hover:bg-muted"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={quizSubmitting || quizRemainingSec <= 0}
                    className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-xs font-semibold hover:opacity-90 disabled:opacity-50"
                  >
                    {quizSubmitting ? "Grading..." : "Submit Quiz"}
                  </button>
                </div>
              </form>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}
