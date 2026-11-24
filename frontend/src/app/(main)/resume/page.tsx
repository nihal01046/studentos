"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  FileText,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  TrendingUp,
  Download,
  Save,
  Plus,
  Eye,
  Edit3,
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
  const [activeTab, setActiveTab] = useState<"builder" | "ats">("builder");

  const { data: resumes, isLoading } = useQuery<ResumeItem[]>({
    queryKey: ["resumes"],
    queryFn: () => apiClient<ResumeItem[]>("/api/v1/resumes/"),
  });

  const primaryResume = resumes?.[0];

  const [resumeTitle, setResumeTitle] = useState(
    primaryResume?.title || "My Software Engineering Résumé"
  );
  const [resumeContent, setResumeContent] = useState(
    primaryResume?.raw_content ||
      `Aarav Sharma
Email: aarav.sharma@example.com | Phone: +91 9876543210 | Kochi, Kerala
GitHub: github.com/aarav | LinkedIn: linkedin.com/in/aarav

PROFESSIONAL SUMMARY
Motivated B.Tech Computer Science student specializing in Python backend architecture, REST API design, and SQL database optimization.

EDUCATION
B.Tech in Computer Science & Engineering
Model Engineering College, Kochi (2022 - 2026) | CGPA: 8.7/10

TECHNICAL SKILLS
- Languages: Python, JavaScript, SQL
- Frameworks: Django, Django REST Framework, Next.js, Node.js
- Databases & Tools: PostgreSQL, SQLite, Git, Docker, Redis

TECHNICAL PROJECTS
1. StudentOS Career Operating System
- Engineered modular Django REST APIs with enveloped response formats and JWT/session authentication.
- Implemented pure deterministic gap analysis algorithms, improving student roadmap accuracy.
- Quantified test suite with 35+ unit tests, maintaining sub-100ms response latencies.

2. Distributed File Storage Node
- Built asynchronous chunk-uploader handling files up to 2GB with SHA-256 integrity validation.
- Reduced failed upload retries by 45% using exponential backoff.`
  );

  const saveResumeMutation = useMutation({
    mutationFn: (payload: any) =>
      apiClient("/api/v1/resumes/", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["resumes"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      alert("Résumé analyzed and saved successfully. ATS score updated!");
    },
  });

  const handleSave = () => {
    saveResumeMutation.mutate({
      title: resumeTitle,
      raw_content: resumeContent,
      is_primary: true,
    });
  };

  const handleExportText = () => {
    const blob = new Blob([resumeContent], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${resumeTitle.replace(/\s+/g, "_")}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const currentAts = primaryResume?.ats_score ?? 82;
  const feedback = primaryResume?.ats_feedback?.breakdown;
  const recommendations = primaryResume?.ats_feedback?.recommendations || [];

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Résumé Builder & ATS Audit
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-primary/10 text-primary">
              Phase 5 Live
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Section completeness, measurable metric density, and keyword coverage against verified role benchmarks.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleExportText}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-secondary text-secondary-foreground text-xs font-semibold rounded-lg hover:bg-secondary/80 transition-colors"
          >
            <Download className="w-3.5 h-3.5" /> Export Plain Text
          </button>
          <button
            onClick={handleSave}
            disabled={saveResumeMutation.isPending}
            className="flex items-center gap-1.5 px-4 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 transition-colors disabled:opacity-50"
          >
            <Save className="w-3.5 h-3.5" />
            {saveResumeMutation.isPending ? "Analyzing..." : "Analyze & Save"}
          </button>
        </div>
      </div>

      {/* Main Grid: Editor on Left, Real-time ATS on Right */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Résumé Editor */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-card border border-border rounded-xl p-4 shadow-sm space-y-3">
            <div>
              <label className="text-xs font-semibold text-muted-foreground block mb-1">
                Document Title
              </label>
              <input
                type="text"
                value={resumeTitle}
                onChange={(e) => setResumeTitle(e.target.value)}
                className="w-full bg-background border border-border rounded-lg px-3 py-2 text-sm font-semibold text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-semibold text-muted-foreground">
                  Résumé Content (Plain text / Markdown)
                </label>
                <span className="text-[10px] text-muted-foreground font-mono">
                  {resumeContent.length} chars &bull; {resumeContent.split(/\s+/).filter(Boolean).length} words
                </span>
              </div>
              <textarea
                rows={22}
                value={resumeContent}
                onChange={(e) => setResumeContent(e.target.value)}
                className="w-full bg-background border border-border rounded-lg p-3 text-xs font-mono text-foreground focus:ring-1 focus:ring-primary focus:outline-none leading-relaxed"
                placeholder="Draft or paste your full résumé text here..."
              />
            </div>
          </div>
        </div>

        {/* Right Column: ATS Audit & Breakdown */}
        <div className="lg:col-span-5 space-y-4">
          {/* ATS Gauge Card */}
          <div className="bg-card border border-border rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                ATS Compatibility Score
              </span>
              <span
                className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${
                  currentAts >= 80
                    ? "bg-emerald-500/15 text-emerald-500"
                    : currentAts >= 60
                    ? "bg-amber-500/15 text-amber-500"
                    : "bg-destructive/15 text-destructive"
                }`}
              >
                {currentAts >= 80 ? "Optimized" : currentAts >= 60 ? "Adequate" : "Needs Review"}
              </span>
            </div>

            <div className="flex items-baseline gap-2 mt-2">
              <span className="text-4xl font-black text-foreground">{currentAts}</span>
              <span className="text-sm font-bold text-muted-foreground">/100</span>
            </div>
            <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
              Based on section completeness, action verbs, quantified metrics, and target role keywords.
            </p>

            {/* Score Component Breakdown */}
            <div className="space-y-3 mt-5 pt-4 border-t border-border">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-muted-foreground">Section Completeness</span>
                  <span className="font-semibold text-foreground">
                    {feedback?.section_completeness?.score || 55} / 60 pts
                  </span>
                </div>
                <div className="w-full bg-muted h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-primary h-full"
                    style={{
                      width: `${((feedback?.section_completeness?.score || 55) / 60) * 100}%`,
                    }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-muted-foreground">Role Keyword Matching</span>
                  <span className="font-semibold text-foreground">
                    {feedback?.keyword_coverage?.score || 20} / 25 pts
                  </span>
                </div>
                <div className="w-full bg-muted h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-blue-500 h-full"
                    style={{
                      width: `${((feedback?.keyword_coverage?.score || 20) / 25) * 100}%`,
                    }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-muted-foreground">Quantified Metrics Density</span>
                  <span className="font-semibold text-foreground">
                    {feedback?.metric_density?.score || 10} / 15 pts
                  </span>
                </div>
                <div className="w-full bg-muted h-1.5 rounded-full overflow-hidden">
                  <div
                    className="bg-emerald-500 h-full"
                    style={{
                      width: `${((feedback?.metric_density?.score || 10) / 15) * 100}%`,
                    }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Keywords Matched vs Missing */}
          {feedback?.keyword_coverage && (
            <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Target Role Skill Coverage
              </h3>

              <div>
                <span className="text-[11px] font-semibold text-emerald-500 block mb-1">
                  Matched Skills ({feedback.keyword_coverage.matched_skills.length})
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {feedback.keyword_coverage.matched_skills.map((s) => (
                    <span
                      key={s}
                      className="text-[10px] px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 font-medium"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              {feedback.keyword_coverage.missing_skills.length > 0 && (
                <div className="pt-2">
                  <span className="text-[11px] font-semibold text-amber-500 block mb-1">
                    Suggested Keywords to Add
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

          {/* Recommendations Card */}
          {recommendations.length > 0 && (
            <div className="bg-card border border-border rounded-xl p-5 shadow-sm space-y-2.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                <AlertCircle className="w-3.5 h-3.5 text-amber-500" /> Actionable Recommendations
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
        </div>
      </div>
    </div>
  );
}
