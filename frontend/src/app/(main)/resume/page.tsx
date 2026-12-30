"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { EmptyState } from "@/components/ui/EmptyState";
import { Button } from "@/components/ui/Button";
import {
  FileText,
  CheckCircle2,
  AlertCircle,
  Download,
  Save,
  Plus,
  Trash2,
} from "lucide-react";

interface ResumeItem {
  id: string;
  title: string;
  raw_content: string;
  sections: Record<string, any>;
  ats_score: number | null;
  ats_feedback: {
    ats_score?: number;
    breakdown?: {
      section_completeness?: { score: number; max: number; details: Record<string, number> };
      keyword_coverage?: {
        score: number;
        max: number;
        matched_count: number;
        matched_skills: string[];
        missing_skills: string[];
      };
      metric_density?: { score: number; max: number; metric_count: number };
    };
    recommendations?: string[];
  };
  is_primary: boolean;
  created_at: string;
}

export default function ResumePage() {
  const queryClient = useQueryClient();

  const { data: resumes, isLoading, isError, error } = useQuery<ResumeItem[]>({
    queryKey: ["resumes"],
    queryFn: () => apiClient<ResumeItem[]>("/api/v1/resumes/"),
  });

  const primaryResume = resumes?.[0] || null;

  const [isComposing, setIsComposing] = useState(false);
  const [selectedResumeId, setSelectedResumeId] = useState<string | null>(null);
  const [resumeTitle, setResumeTitle] = useState("");
  const [resumeContent, setResumeContent] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (resumes && resumes.length > 0) {
      const target = resumes.find((r) => r.id === selectedResumeId) || resumes[0];
      setSelectedResumeId(target.id);
      setResumeTitle(target.title);
      setResumeContent(target.raw_content);
      setIsComposing(true);
    } else if (resumes && resumes.length === 0) {
      setSelectedResumeId(null);
      if (!isComposing) {
        setResumeTitle("");
        setResumeContent("");
      }
    }
  }, [resumes]);

  const activeResume = resumes?.find((r) => r.id === selectedResumeId) || primaryResume;

  const saveResumeMutation = useMutation({
    mutationFn: (payload: { id: string | null; title: string; raw_content: string; is_primary: boolean }) => {
      if (payload.id) {
        return apiClient<ResumeItem>(`/api/v1/resumes/${payload.id}/`, {
          method: "PATCH",
          body: JSON.stringify({
            title: payload.title,
            raw_content: payload.raw_content,
            is_primary: true,
          }),
        });
      }
      return apiClient<ResumeItem>("/api/v1/resumes/", {
        method: "POST",
        body: JSON.stringify({
          title: payload.title,
          raw_content: payload.raw_content,
          is_primary: true,
        }),
      });
    },
    onSuccess: (saved) => {
      setSelectedResumeId(saved.id);
      setConfirmDelete(false);
      setErrorMsg(null);
      setStatusMsg(
        `Resume saved and analyzed. Computed ATS Compatibility Score: ${saved.ats_score ?? 0}/100.`
      );
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
    },
    onError: (err: any) => {
      setStatusMsg(null);
      setErrorMsg(err?.error?.message || "Failed to save resume.");
    },
  });

  const deleteResumeMutation = useMutation({
    mutationFn: (id: string) =>
      apiClient(`/api/v1/resumes/${id}/`, {
        method: "DELETE",
      }),
    onSuccess: () => {
      setSelectedResumeId(null);
      setResumeTitle("");
      setResumeContent("");
      setIsComposing(false);
      setConfirmDelete(false);
      setErrorMsg(null);
      setStatusMsg("Resume deleted.");
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
    },
    onError: (err: any) => {
      setStatusMsg(null);
      setErrorMsg(err?.error?.message || "Failed to delete resume.");
    },
  });

  const handleSave = () => {
    if (!resumeTitle.trim()) {
      setErrorMsg("Enter a document title before saving.");
      return;
    }
    if (!resumeContent.trim()) {
      setErrorMsg("Enter your resume text before running ATS analysis.");
      return;
    }
    setErrorMsg(null);
    saveResumeMutation.mutate({
      id: selectedResumeId,
      title: resumeTitle.trim(),
      raw_content: resumeContent,
      is_primary: true,
    });
  };

  const handleExportText = () => {
    if (!resumeContent.trim()) return;
    const blob = new Blob([resumeContent], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${(resumeTitle || "resume").replace(/\s+/g, "_")}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const startNewBlankDraft = () => {
    setSelectedResumeId(null);
    setResumeTitle("My Software Engineering Resume");
    setResumeContent("");
    setIsComposing(true);
    setConfirmDelete(false);
    setStatusMsg(null);
    setErrorMsg(null);
  };

  const analyzedAts = activeResume?.ats_score ?? null;
  const feedback = activeResume?.ats_feedback?.breakdown;
  const recommendations = activeResume?.ats_feedback?.recommendations || [];

  if (isLoading) {
    return (
      <div className="p-8 text-center text-sm text-muted-foreground" role="status">
        Loading resumes...
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Resume Builder &amp; ATS Audit
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-primary/10 text-primary">
              Deterministic ATS
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Section completeness, quantified impact density, and keyword coverage against your target role.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isComposing && (
            <>
              <Button variant="outline" size="sm" onClick={handleExportText} disabled={!resumeContent.trim()}>
                <Download className="w-3.5 h-3.5" /> Export Plain Text
              </Button>
              {selectedResumeId && (
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => setConfirmDelete(true)}
                  disabled={deleteResumeMutation.isPending}
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete
                </Button>
              )}
              <Button
                size="sm"
                onClick={handleSave}
                isLoading={saveResumeMutation.isPending}
              >
                <Save className="w-3.5 h-3.5" />
                {selectedResumeId ? "Update & Re-Analyze" : "Analyze & Save"}
              </Button>
            </>
          )}
          {!isComposing && (
            <Button size="sm" onClick={startNewBlankDraft}>
              <Plus className="w-3.5 h-3.5" /> Create Resume
            </Button>
          )}
        </div>
      </div>

      {isError && (
        <div role="alert" className="rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 p-3.5 text-xs text-red-800 dark:text-red-300">
          {(error as any)?.error?.message || "Failed to load resumes."}
        </div>
      )}

      {errorMsg && (
        <div role="alert" className="rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 p-3.5 text-xs text-red-800 dark:text-red-300 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {statusMsg && (
        <div role="status" className="rounded-lg border border-green-300 bg-green-50 dark:bg-green-950/30 p-3.5 text-xs text-green-800 dark:text-green-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{statusMsg}</span>
        </div>
      )}

      {confirmDelete && selectedResumeId && (
        <div role="alertdialog" aria-labelledby="confirm-del-resume-title" className="rounded-xl border border-red-300 bg-red-50 dark:bg-red-950/30 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 id="confirm-del-resume-title" className="text-sm font-semibold text-red-900 dark:text-red-200">
              Delete &ldquo;{resumeTitle}&rdquo;?
            </h2>
            <p className="text-xs text-red-800 dark:text-red-300 mt-0.5">
              Your Resume component in Readiness will revert to the unmeasured neutral prior until another resume is saved.
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <Button variant="outline" size="sm" onClick={() => setConfirmDelete(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              size="sm"
              isLoading={deleteResumeMutation.isPending}
              onClick={() => deleteResumeMutation.mutate(selectedResumeId)}
            >
              Confirm Delete
            </Button>
          </div>
        </div>
      )}

      {!isComposing && (!resumes || resumes.length === 0) ? (
        <EmptyState
          icon={FileText}
          title="No resume added yet"
          description="You haven't drafted or analyzed a resume yet. Your Readiness Score treats the resume component as 'Not measured yet' (neutral 50.0 prior) until you save a real resume."
          actionText="Create Your Resume"
          actionOnClick={startNewBlankDraft}
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left Column: Resume Editor */}
          <div className="lg:col-span-7 space-y-4">
            <div className="bg-card border border-border rounded-xl p-4 shadow-sm space-y-3">
              <div>
                <label htmlFor="resume-title-input" className="text-xs font-semibold text-muted-foreground block mb-1">
                  Document Title
                </label>
                <input
                  id="resume-title-input"
                  type="text"
                  value={resumeTitle}
                  onChange={(e) => setResumeTitle(e.target.value)}
                  placeholder="e.g. Backend Engineering Resume"
                  className="w-full bg-background border border-input rounded-lg px-3 py-2 text-sm font-semibold text-foreground focus-visible:ring-2 focus-visible:ring-primary focus:outline-none"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label htmlFor="resume-content-input" className="text-xs font-semibold text-muted-foreground">
                    Resume Content (Plain text / Markdown)
                  </label>
                  <span className="text-[10px] text-muted-foreground font-mono">
                    {resumeContent.length} chars &bull; {resumeContent.split(/\s+/).filter(Boolean).length} words
                  </span>
                </div>
                <textarea
                  id="resume-content-input"
                  rows={20}
                  value={resumeContent}
                  onChange={(e) => setResumeContent(e.target.value)}
                  className="w-full bg-background border border-input rounded-lg p-3 text-xs font-mono text-foreground focus-visible:ring-2 focus-visible:ring-primary focus:outline-none leading-relaxed"
                  placeholder="Write or paste your actual Contact info, Education, Technical Skills, Projects, and Experience here..."
                />
              </div>
            </div>
          </div>

          {/* Right Column: ATS Audit & Breakdown */}
          <div className="lg:col-span-5 space-y-4">
            {activeResume && analyzedAts !== null ? (
              <>
                <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                      ATS Compatibility Score
                    </span>
                    <span
                      className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${
                        analyzedAts >= 80
                          ? "bg-green-500/15 text-green-700 dark:text-green-300"
                          : analyzedAts >= 60
                          ? "bg-amber-500/15 text-amber-800 dark:text-amber-300"
                          : "bg-red-500/15 text-red-700 dark:text-red-300"
                      }`}
                    >
                      {analyzedAts >= 80 ? "Strong" : analyzedAts >= 60 ? "Adequate" : "Needs Work"}
                    </span>
                  </div>

                  <div className="flex items-baseline gap-2 mt-2">
                    <span className="text-4xl font-black text-foreground">{analyzedAts}</span>
                    <span className="text-sm font-bold text-muted-foreground">/100</span>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
                    Computed from section completeness (60 pts), role keyword coverage (25 pts), and quantified achievements (15 pts).
                  </p>

                  <div className="space-y-3 mt-5 pt-4 border-t border-border">
                    <div>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-muted-foreground">Section Completeness</span>
                        <span className="font-semibold text-foreground">
                          {feedback?.section_completeness?.score ?? 0} / 60 pts
                        </span>
                      </div>
                      <div className="w-full bg-muted h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-primary h-full"
                          style={{
                            width: `${((feedback?.section_completeness?.score ?? 0) / 60) * 100}%`,
                          }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-muted-foreground">Role Keyword Matching</span>
                        <span className="font-semibold text-foreground">
                          {feedback?.keyword_coverage?.score ?? 0} / 25 pts
                        </span>
                      </div>
                      <div className="w-full bg-muted h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-primary/80 h-full"
                          style={{
                            width: `${((feedback?.keyword_coverage?.score ?? 0) / 25) * 100}%`,
                          }}
                        />
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between text-xs mb-1">
                        <span className="text-muted-foreground">Quantified Achievements</span>
                        <span className="font-semibold text-foreground">
                          {feedback?.metric_density?.score ?? 0} / 15 pts
                        </span>
                      </div>
                      <div className="w-full bg-muted h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-green-600 h-full"
                          style={{
                            width: `${((feedback?.metric_density?.score ?? 0) / 15) * 100}%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                {feedback?.keyword_coverage && (
                  <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                      Target Role Skill Coverage
                    </h3>

                    <div>
                      <span className="text-[11px] font-semibold text-green-700 dark:text-green-400 block mb-1">
                        Matched Skills ({feedback.keyword_coverage.matched_skills.length})
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {feedback.keyword_coverage.matched_skills.map((s) => (
                          <span
                            key={s}
                            className="text-[10px] px-2 py-0.5 rounded bg-green-500/10 text-green-700 dark:text-green-300 font-medium"
                          >
                            {s}
                          </span>
                        ))}
                      </div>
                    </div>

                    {feedback.keyword_coverage.missing_skills.length > 0 && (
                      <div className="pt-2">
                        <span className="text-[11px] font-semibold text-amber-700 dark:text-amber-400 block mb-1">
                          Missing Keywords ({feedback.keyword_coverage.missing_skills.length})
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                          {feedback.keyword_coverage.missing_skills.map((s) => (
                            <span
                              key={s}
                              className="text-[10px] px-2 py-0.5 rounded bg-muted text-muted-foreground font-medium"
                            >
                              + {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {recommendations.length > 0 && (
                  <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-2.5">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <AlertCircle className="w-3.5 h-3.5 text-amber-600" /> Actionable Recommendations
                    </h3>
                    <ul className="space-y-2 text-xs text-muted-foreground">
                      {recommendations.map((rec, i) => (
                        <li key={i} className="flex items-start gap-2 leading-relaxed">
                          <span className="text-primary font-bold">&bull;</span>
                          <span>{rec}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            ) : (
              <div className="bg-card border border-dashed border-border rounded-xl p-6 text-center space-y-2">
                <FileText className="w-8 h-8 text-muted-foreground mx-auto" />
                <h2 className="text-sm font-semibold text-foreground">ATS Score: Not Measured Yet</h2>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  Save your drafted resume to compute a deterministic ATS breakdown. GO StudentOS never estimates or displays a score without saved resume text.
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
