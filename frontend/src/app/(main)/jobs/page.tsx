"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { useAuth } from "@/lib/session";
import {
  Briefcase,
  Search,
  MapPin,
  Building2,
  DollarSign,
  CheckCircle2,
  Bookmark,
  Send,
  Sparkles,
  ExternalLink,
  ShieldCheck,
  ChevronRight,
  PlusCircle,
  Trash2,
  X,
  Filter,
} from "lucide-react";

interface JobItem {
  id: string;
  title: string;
  company_name: string;
  role_title?: string | null;
  role_slug?: string | null;
  college_id?: number | null;
  college_name?: string | null;
  is_college_scoped?: boolean;
  location: string;
  work_mode: "remote" | "onsite" | "hybrid";
  salary_min: string | null;
  salary_max: string | null;
  currency: string;
  source_verified: boolean;
  is_demo?: boolean;
  match_score: number;
  created_at: string;
}

interface JobDetail extends JobItem {
  description: string;
  source_url: string;
  skills_required: Array<{ id: number; name: string; slug: string; category: string }>;
  match_detail?: {
    match_score: number;
    matched_skills: Array<{ name: string; level: number; effective: number }>;
    missing_skills: Array<{ name: string }>;
    total_required: number;
  };
}

interface ApplicationItem {
  id: string;
  job: JobItem;
  status: "saved" | "applied" | "screening" | "interviewing" | "offered" | "rejected";
  applied_date: string | null;
  match_score: number;
  notes: string;
}

interface FunnelStats {
  saved: number;
  applied: number;
  screening: number;
  interviewing: number;
  offered: number;
  rejected: number;
  total: number;
}

export default function JobsPage() {
  const { user } = useAuth();
  const canPostVerifiedJobs = user?.role === "tpo" || user?.role === "admin";
  const isAdminUser = user?.role === "admin";
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"explore" | "tracker">("explore");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedWorkMode, setSelectedWorkMode] = useState("");
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);

  // TPO / Admin Job Posting Modal State
  const [showPostModal, setShowPostModal] = useState(false);
  const [jobTitle, setJobTitle] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [jobRoleSlug, setJobRoleSlug] = useState("");
  const [jobLocation, setJobLocation] = useState("");
  const [jobWorkMode, setJobWorkMode] = useState<"remote" | "onsite" | "hybrid">("hybrid");
  const [salaryMin, setSalaryMin] = useState("");
  const [salaryMax, setSalaryMax] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [selectedSkillSlugs, setSelectedSkillSlugs] = useState<string[]>([]);
  const [postGlobal, setPostGlobal] = useState(false);

  useEffect(() => {
    if (!showPostModal && !selectedJobId) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setShowPostModal(false);
        setSelectedJobId(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [showPostModal, selectedJobId]);

  const { data: availableRoles = [] } = useQuery<Array<{ slug: string; title: string }>>({
    queryKey: ["job-roles"],
    queryFn: () => apiClient<Array<{ slug: string; title: string }>>("/api/v1/careers/roles/"),
    enabled: canPostVerifiedJobs,
  });

  const { data: skillCatalog = [] } = useQuery<Array<{ slug: string; name: string }>>({
    queryKey: ["careers-skills-catalog"],
    queryFn: () => apiClient<Array<{ slug: string; name: string }>>("/api/v1/careers/skills/"),
    enabled: canPostVerifiedJobs,
  });

  const createJobMutation = useMutation({
    mutationFn: () =>
      apiClient("/api/v1/jobs/", {
        method: "POST",
        body: JSON.stringify({
          title: jobTitle.trim(),
          company_name: companyName.trim(),
          role_slug: jobRoleSlug || null,
          is_global: isAdminUser ? postGlobal : false,
          location: jobLocation.trim(),
          work_mode: jobWorkMode,
          salary_min: salaryMin ? salaryMin : null,
          salary_max: salaryMax ? salaryMax : null,
          source_url: sourceUrl.trim(),
          description: jobDescription.trim(),
          skills_required_slugs: selectedSkillSlugs,
        }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      setShowPostModal(false);
      setJobTitle("");
      setCompanyName("");
      setJobRoleSlug("");
      setJobLocation("");
      setSalaryMin("");
      setSalaryMax("");
      setSourceUrl("");
      setJobDescription("");
      setSelectedSkillSlugs([]);
      setPostGlobal(false);
      setActionErr(null);
      setActionMsg("Verified job posting published.");
    },
    onError: (err: any) => {
      setActionMsg(null);
      setActionErr(err?.error?.message || "Failed to publish verified job.");
    },
  });

  const archiveJobMutation = useMutation({
    mutationFn: (jobId: string) =>
      apiClient(`/api/v1/jobs/${jobId}/`, { method: "DELETE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["jobs"] });
      setSelectedJobId(null);
      setActionErr(null);
      setActionMsg("Verified job archived.");
    },
    onError: (err: any) => {
      setActionMsg(null);
      setActionErr(err?.error?.message || "Failed to archive verified job.");
    },
  });

  // Queries
  const { data: jobs, isLoading: loadingJobs } = useQuery<JobItem[]>({
    queryKey: ["jobs", searchQuery, selectedWorkMode],
    queryFn: () => {
      const params = new URLSearchParams();
      if (searchQuery) params.set("q", searchQuery);
      if (selectedWorkMode) params.set("work_mode", selectedWorkMode);
      return apiClient<JobItem[]>(`/api/v1/jobs/?${params.toString()}`);
    },
  });

  const { data: applications } = useQuery<ApplicationItem[]>({
    queryKey: ["applications"],
    queryFn: () => apiClient<ApplicationItem[]>("/api/v1/jobs/applications/"),
  });

  const { data: funnel } = useQuery<FunnelStats>({
    queryKey: ["funnel-stats"],
    queryFn: () => apiClient<FunnelStats>("/api/v1/jobs/applications/funnel/"),
  });

  const { data: jobDetail } = useQuery<JobDetail>({
    queryKey: ["job-detail", selectedJobId],
    queryFn: () => apiClient<JobDetail>(`/api/v1/jobs/${selectedJobId}/`),
    enabled: !!selectedJobId,
  });

  // Mutations
  const applyMutation = useMutation({
    mutationFn: ({ jobId, status }: { jobId: string; status: string }) =>
      apiClient("/api/v1/jobs/applications/", {
        method: "POST",
        body: JSON.stringify({ job_id: jobId, status }),
      }),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ["applications"] });
      queryClient.invalidateQueries({ queryKey: ["funnel-stats"] });
      setActionErr(null);
      setActionMsg(vars.status === "applied" ? "Marked as Applied." : "Job saved to your tracker.");
    },
    onError: (err: any) => {
      setActionMsg(null);
      setActionErr(err?.error?.message || "Failed to update application.");
    },
  });

  const updateStatusMutation = useMutation({
    mutationFn: ({ appId, status }: { appId: string; status: string }) =>
      apiClient(`/api/v1/jobs/applications/${appId}/`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["applications"] });
      queryClient.invalidateQueries({ queryKey: ["funnel-stats"] });
    },
  });

  const formatSalary = (min: string | null, max: string | null) => {
    if (!min && !max) return "Competitive Industry Standard";
    const minLPA = min ? (parseFloat(min) / 100000).toFixed(1) : null;
    const maxLPA = max ? (parseFloat(max) / 100000).toFixed(1) : null;
    if (minLPA && maxLPA) return `₹${minLPA} - ₹${maxLPA} LPA`;
    return minLPA ? `₹${minLPA}+ LPA` : `Up to ₹${maxLPA} LPA`;
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              Verified Jobs & Application Tracker
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-primary/10 text-primary">
              Phase 6 Live
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Genuine verified job listings from direct employers. Match scores computed deterministically from your skills.
          </p>
        </div>

        {/* Tab switch & TPO/Admin Action */}
        <div className="flex flex-wrap items-center gap-2">
          {canPostVerifiedJobs && (
            <button
              type="button"
              onClick={() => {
                setActionErr(null);
                setShowPostModal(true);
              }}
              className="px-3.5 py-1.5 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:opacity-90 transition-opacity flex items-center gap-1.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            >
              <PlusCircle className="w-3.5 h-3.5" />
              Post Verified Job
            </button>
          )}
          <div className="flex items-center gap-1 bg-muted p-1 rounded-lg">
          <button
            onClick={() => setActiveTab("explore")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "explore"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Explore Openings ({jobs?.length || 0})
          </button>
          <button
            onClick={() => setActiveTab("tracker")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "tracker"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Application Funnel ({applications?.length || 0})
          </button>
          </div>
        </div>
      </div>

      {actionMsg && (
        <div role="status" className="rounded-lg border border-green-300 bg-green-50 dark:bg-green-950/30 p-3 text-xs text-green-800 dark:text-green-300 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{actionMsg}</span>
        </div>
      )}

      {actionErr && (
        <div role="alert" className="rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 p-3 text-xs text-red-800 dark:text-red-300">
          {actionErr}
        </div>
      )}

      {/* Funnel Metrics Bar */}
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
        {[
          { label: "Saved", count: funnel?.saved ?? 0, color: "text-muted-foreground" },
          { label: "Applied", count: funnel?.applied ?? 0, color: "text-blue-500" },
          { label: "Screening", count: funnel?.screening ?? 0, color: "text-amber-500" },
          { label: "Interviewing", count: funnel?.interviewing ?? 0, color: "text-primary" },
          { label: "Offered", count: funnel?.offered ?? 0, color: "text-emerald-500" },
          { label: "Rejected", count: funnel?.rejected ?? 0, color: "text-muted-foreground" },
        ].map((step) => (
          <div key={step.label} className="p-3 rounded-xl border border-border bg-card shadow-sm">
            <span className="text-[10px] uppercase font-bold text-muted-foreground block">
              {step.label}
            </span>
            <span className={`text-xl font-black mt-0.5 block ${step.color}`}>
              {step.count}
            </span>
          </div>
        ))}
      </div>

      {/* TAB 1: EXPLORE JOBS */}
      {activeTab === "explore" && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="w-4 h-4 absolute left-3 top-3 text-muted-foreground" />
              <input
                type="text"
                placeholder="Search by title, company, or keyword..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-card border border-border rounded-xl pl-9 pr-4 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
              />
            </div>
            <select
              value={selectedWorkMode}
              onChange={(e) => setSelectedWorkMode(e.target.value)}
              className="bg-card border border-border rounded-xl px-3 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
            >
              <option value="">All Work Modes</option>
              <option value="remote">Remote Only</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">Onsite</option>
            </select>
          </div>

          {/* Job Cards List */}
          {loadingJobs ? (
            <div className="py-12 text-center text-sm text-muted-foreground">Loading verified jobs...</div>
          ) : jobs && jobs.length > 0 ? (
            <div className="space-y-3">
              {jobs.map((job) => {
                const isMatchHigh = job.match_score >= 60;

                return (
                  <div
                    key={job.id}
                    className="p-4 rounded-xl border border-border bg-card shadow-sm hover:border-primary/40 transition-all flex flex-col md:flex-row md:items-center justify-between gap-4"
                  >
                    <div className="space-y-1.5 max-w-xl">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-bold text-sm text-foreground">{job.title}</span>
                        {job.is_demo ? (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-700 dark:text-amber-300">
                            DEMO DATA — NOT A REAL JOB
                          </span>
                        ) : job.source_verified ? (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-green-500/10 text-green-700 dark:text-green-300 flex items-center gap-1">
                            <ShieldCheck className="w-3 h-3" /> Verified Employer
                          </span>
                        ) : null}
                        <span className="text-[10px] font-medium px-2 py-0.5 rounded bg-muted text-muted-foreground uppercase">
                          {job.work_mode}
                        </span>
                      </div>

                      <div className="flex items-center gap-3 text-xs text-muted-foreground flex-wrap">
                        <span className="flex items-center gap-1 font-semibold text-foreground">
                          <Building2 className="w-3.5 h-3.5" /> {job.company_name}
                        </span>
                        <span>&bull;</span>
                        <span className="flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5" /> {job.location}
                        </span>
                        <span>&bull;</span>
                        <span className="font-mono text-foreground font-semibold">
                          {formatSalary(job.salary_min, job.salary_max)}
                        </span>
                      </div>
                    </div>

                    {/* Match Score & Action Buttons */}
                    <div className="flex items-center gap-3 shrink-0 self-end md:self-center">
                      <div className="text-right">
                        <span
                          className={`text-xs font-bold block ${
                            isMatchHigh ? "text-emerald-600" : "text-amber-500"
                          }`}
                        >
                          {job.match_score}% Match
                        </span>
                        <span className="text-[9px] text-muted-foreground">Computed signal</span>
                      </div>

                      <button
                        onClick={() => setSelectedJobId(job.id)}
                        className="px-3 py-1.5 bg-muted text-foreground text-xs font-semibold rounded-lg hover:bg-slate-200 dark:hover:bg-slate-800 transition-colors"
                      >
                        Inspect
                      </button>

                      <button
                        onClick={() => applyMutation.mutate({ jobId: job.id, status: "applied" })}
                        disabled={applyMutation.isPending}
                        className="px-3.5 py-1.5 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 transition-colors flex items-center gap-1.5 disabled:opacity-50"
                      >
                        <Send className="w-3 h-3" /> Apply
                      </button>

                      {canPostVerifiedJobs && (isAdminUser || job.is_college_scoped) && (
                        <button
                          type="button"
                          onClick={() => archiveJobMutation.mutate(job.id)}
                          disabled={archiveJobMutation.isPending}
                          aria-label={`Archive ${job.title}`}
                          className="p-1.5 rounded-lg border border-red-300 dark:border-red-900 text-red-700 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="py-12 text-center text-sm text-muted-foreground border border-dashed border-border rounded-xl space-y-1.5">
              <p className="font-medium text-foreground">No verified jobs are currently available.</p>
              <p className="text-xs">
                Verified employer openings appear here when ingested from a configured verified job feed.
              </p>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: APPLICATION TRACKER */}
      {activeTab === "tracker" && (
        <div className="space-y-4">
          {applications && applications.length > 0 ? (
            <div className="space-y-3">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="p-4 rounded-xl border border-border bg-card shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-sm text-foreground">{app.job.title}</span>
                      <span className="text-xs text-muted-foreground">at {app.job.company_name}</span>
                    </div>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {app.job.location} &bull; Match: <strong>{app.match_score}%</strong> &bull;{" "}
                      {app.applied_date ? `Applied: ${app.applied_date}` : "Saved"}
                    </p>
                  </div>

                  {/* Stage Selector */}
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">Status:</span>
                    <select
                      value={app.status}
                      onChange={(e) =>
                        updateStatusMutation.mutate({ appId: app.id, status: e.target.value })
                      }
                      className="bg-background border border-border rounded-lg px-2.5 py-1 text-xs font-semibold text-foreground focus:ring-1 focus:ring-primary focus:outline-none capitalize"
                    >
                      <option value="saved">Saved</option>
                      <option value="applied">Applied</option>
                      <option value="screening">Screening</option>
                      <option value="interviewing">Interviewing</option>
                      <option value="offered">Offered</option>
                      <option value="rejected">Rejected</option>
                    </select>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-muted-foreground border border-dashed border-border rounded-xl">
              You haven&rsquo;t saved or applied to any jobs yet. Browse verified openings in the Explore tab.
            </div>
          )}
        </div>
      )}

      {/* Job Detail Modal */}
      {selectedJobId && jobDetail && (
        <div className="fixed inset-0 z-50 bg-background/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-card border border-border rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between border-b border-border pb-3">
              <div>
                <span className="text-[10px] font-bold text-emerald-600 bg-emerald-500/10 px-2 py-0.5 rounded uppercase">
                  Verified Opportunity
                </span>
                <h3 className="text-lg font-bold text-foreground mt-1">{jobDetail.title}</h3>
                <p className="text-xs text-muted-foreground">
                  {jobDetail.company_name} &bull; {jobDetail.location} ({jobDetail.work_mode})
                </p>
              </div>
              <button
                onClick={() => setSelectedJobId(null)}
                className="p-1 text-muted-foreground hover:text-foreground rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Compensation & Match Banner */}
            <div className="p-3.5 rounded-xl border border-border bg-background/50 flex items-center justify-between text-xs">
              <div>
                <span className="text-muted-foreground block text-[11px]">Estimated Compensation</span>
                <span className="font-bold text-sm text-foreground">
                  {formatSalary(jobDetail.salary_min, jobDetail.salary_max)}
                </span>
              </div>
              <div className="text-right">
                <span className="text-muted-foreground block text-[11px]">Your Match Signal</span>
                <span className="font-bold text-sm text-emerald-600">
                  {jobDetail.match_score}% Match
                </span>
              </div>
            </div>

            {/* Skill Match Breakdown */}
            {jobDetail.match_detail && (
              <div className="space-y-2">
                <h4 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Required Competency Breakdown
                </h4>
                <div className="flex flex-wrap gap-2 text-xs">
                  {jobDetail.match_detail.matched_skills.map((s) => (
                    <span
                      key={s.name}
                      className="px-2.5 py-1 rounded-md bg-emerald-500/10 text-emerald-600 font-medium flex items-center gap-1"
                    >
                      <CheckCircle2 className="w-3 h-3" /> {s.name} ({s.effective}% demonstrated)
                    </span>
                  ))}
                  {jobDetail.match_detail.missing_skills.map((s) => (
                    <span
                      key={s.name}
                      className="px-2.5 py-1 rounded-md bg-destructive/10 text-destructive font-medium"
                    >
                      Missing: {s.name}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Description */}
            <div className="space-y-1.5 pt-2 border-t border-border">
              <h4 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Role Description & Expectations
              </h4>
              <p className="text-xs text-foreground leading-relaxed whitespace-pre-line">
                {jobDetail.description}
              </p>
            </div>

            {/* Actions */}
            <div className="flex items-center justify-end gap-2 pt-4 border-t border-border">
              {jobDetail.source_url && (
                <a
                  href={jobDetail.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="px-3.5 py-2 border border-border text-xs font-semibold rounded-lg hover:bg-muted flex items-center gap-1.5"
                >
                  <ExternalLink className="w-3.5 h-3.5" /> Company Portal
                </a>
              )}
              <button
                onClick={() => {
                  applyMutation.mutate({ jobId: jobDetail.id, status: "applied" });
                  setSelectedJobId(null);
                }}
                className="px-4 py-2 bg-primary text-primary-foreground text-xs font-semibold rounded-lg hover:bg-primary/90 flex items-center gap-1.5"
              >
                <Send className="w-3.5 h-3.5" /> Mark as Applied
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Post Verified Job Modal (TPO / Admin Only) */}
      {showPostModal && canPostVerifiedJobs && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="post-verified-job-title"
          className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={(e) => {
            if (e.target === e.currentTarget) setShowPostModal(false);
          }}
        >
          <div className="bg-card text-card-foreground border border-border rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between border-b border-border pb-3">
              <div>
                <h3 id="post-verified-job-title" className="text-lg font-bold">
                  Post Verified Job Opportunity
                </h3>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {isAdminUser
                    ? "Published openings appear immediately with deterministic student match scores."
                    : "TPO postings are automatically scoped to students in your assigned verified college."}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowPostModal(false)}
                aria-label="Close post job dialog"
                className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                createJobMutation.mutate();
              }}
              className="space-y-4"
            >
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label htmlFor="job-title-input" className="block text-xs font-medium mb-1">
                    Job Title
                  </label>
                  <input
                    id="job-title-input"
                    required
                    value={jobTitle}
                    onChange={(e) => setJobTitle(e.target.value)}
                    placeholder="Backend Engineer (2027 Batch)"
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>
                <div>
                  <label htmlFor="job-company-input" className="block text-xs font-medium mb-1">
                    Employer / Company Name
                  </label>
                  <input
                    id="job-company-input"
                    required
                    value={companyName}
                    onChange={(e) => setCompanyName(e.target.value)}
                    placeholder="Verified Hiring Partner"
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>
                <div>
                  <label htmlFor="job-location-input" className="block text-xs font-medium mb-1">
                    Location
                  </label>
                  <input
                    id="job-location-input"
                    required
                    value={jobLocation}
                    onChange={(e) => setJobLocation(e.target.value)}
                    placeholder="Bengaluru / Remote"
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>
                <div>
                  <label htmlFor="job-work-mode" className="block text-xs font-medium mb-1">
                    Work Mode
                  </label>
                  <select
                    id="job-work-mode"
                    value={jobWorkMode}
                    onChange={(e) => setJobWorkMode(e.target.value as "remote" | "onsite" | "hybrid")}
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  >
                    <option value="hybrid">Hybrid</option>
                    <option value="remote">Remote</option>
                    <option value="onsite">Onsite</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="job-role-select" className="block text-xs font-medium mb-1">
                    Target Career Role (Optional)
                  </label>
                  <select
                    id="job-role-select"
                    value={jobRoleSlug}
                    onChange={(e) => setJobRoleSlug(e.target.value)}
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  >
                    <option value="">General Role</option>
                    {availableRoles.map((r) => (
                      <option key={r.slug} value={r.slug}>
                        {r.title}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="job-source-url" className="block text-xs font-medium mb-1">
                    Official Application URL (Optional)
                  </label>
                  <input
                    id="job-source-url"
                    type="url"
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                    placeholder="https://careers.example.edu/opening"
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>
                <div>
                  <label htmlFor="job-sal-min" className="block text-xs font-medium mb-1">
                    Minimum Annual CTC (INR, Optional)
                  </label>
                  <input
                    id="job-sal-min"
                    type="number"
                    min="0"
                    step="1000"
                    value={salaryMin}
                    onChange={(e) => setSalaryMin(e.target.value)}
                    placeholder="600000"
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>
                <div>
                  <label htmlFor="job-sal-max" className="block text-xs font-medium mb-1">
                    Maximum Annual CTC (INR, Optional)
                  </label>
                  <input
                    id="job-sal-max"
                    type="number"
                    min="0"
                    step="1000"
                    value={salaryMax}
                    onChange={(e) => setSalaryMax(e.target.value)}
                    placeholder="1000000"
                    className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>
              </div>

              {isAdminUser && (
                <label className="flex items-center gap-2 text-xs cursor-pointer">
                  <input
                    type="checkbox"
                    checked={postGlobal}
                    onChange={(e) => setPostGlobal(e.target.checked)}
                    className="h-4 w-4 rounded border-input text-primary focus-visible:ring-2 focus-visible:ring-primary"
                  />
                  <span>Publish globally across all colleges</span>
                </label>
              )}

              <div>
                <span className="block text-xs font-medium mb-1.5">Required Skills (Optional)</span>
                <div className="flex flex-wrap gap-1.5 max-h-28 overflow-y-auto p-2 rounded-lg border border-border bg-muted/30">
                  {skillCatalog.slice(0, 24).map((sk) => {
                    const checked = selectedSkillSlugs.includes(sk.slug);
                    return (
                      <button
                        key={sk.slug}
                        type="button"
                        onClick={() =>
                          setSelectedSkillSlugs((prev) =>
                            checked ? prev.filter((s) => s !== sk.slug) : [...prev, sk.slug]
                          )
                        }
                        className={`px-2 py-1 rounded text-[11px] font-medium border transition-colors ${
                          checked
                            ? "bg-primary text-primary-foreground border-primary"
                            : "bg-background text-muted-foreground border-border hover:text-foreground"
                        }`}
                      >
                        {sk.name}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label htmlFor="job-desc-input" className="block text-xs font-medium mb-1">
                  Description &amp; Eligibility Criteria
                </label>
                <textarea
                  id="job-desc-input"
                  required
                  rows={3}
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Describe verified role responsibilities, batch eligibility, and selection stages."
                  className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowPostModal(false)}
                  className="px-3.5 py-2 rounded-lg border border-border text-xs font-medium hover:bg-muted"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createJobMutation.isPending}
                  className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-xs font-semibold hover:opacity-90 disabled:opacity-50"
                >
                  {createJobMutation.isPending ? "Publishing..." : "Publish Verified Job"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
