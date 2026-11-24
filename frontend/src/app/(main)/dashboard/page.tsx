"use client";

import React from "react";
import Link from "next/link";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { StudentProfile, OnboardingSummary } from "@/lib/types";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { Button } from "@/components/ui/Button";
import { PhaseBadge } from "@/components/layout/PhaseBadge";
import {
  Target,
  Sparkles,
  ArrowRight,
  Compass,
  Calendar,
  AlertCircle,
  FileCheck2,
} from "lucide-react";

interface ReadinessData {
  score: number;
  confidence: string;
  explanation: string;
}

interface GapSummary {
  match_score: number;
  critical: number;
  high: number;
  role?: { title: string; slug: string };
}

interface DailyAction {
  task_id: string;
  title: string;
  description: string;
  estimated_minutes: number;
  skill_name: string;
  status: string;
  priority_rank: number;
  reason: string;
}

interface DailyActionsResponse {
  roadmap_id: string;
  role_title: string;
  daily_study_minutes: number;
  total_actions: number;
  actions: DailyAction[];
}

interface AcademicDeadline {
  id: string;
  type: string;
  title: string;
  subject_name: string;
  date: string;
  days_remaining: number;
  urgency: string;
}

export default function DashboardPage() {
  const queryClient = useQueryClient();

  const { data: profile } = useQuery<StudentProfile>({
    queryKey: ["profile"],
    queryFn: () => apiClient<StudentProfile>("/api/v1/profile/"),
  });

  const { data: onboarding } = useQuery<OnboardingSummary>({
    queryKey: ["profile", "onboarding"],
    queryFn: () => apiClient<OnboardingSummary>("/api/v1/profile/onboarding/"),
  });

  const { data: readiness } = useQuery<ReadinessData>({
    queryKey: ["readiness"],
    queryFn: () => apiClient<ReadinessData>("/api/v1/readiness/"),
  });

  const { data: gapSummary } = useQuery<GapSummary>({
    queryKey: ["gap-summary"],
    queryFn: () => apiClient<GapSummary>("/api/v1/careers/gaps/summary/"),
  });

  const { data: dailyData } = useQuery<DailyActionsResponse>({
    queryKey: ["daily-actions"],
    queryFn: () => apiClient<DailyActionsResponse>("/api/v1/roadmap/daily/"),
  });

  const { data: deadlines } = useQuery<AcademicDeadline[]>({
    queryKey: ["academic-deadlines"],
    queryFn: () => apiClient<AcademicDeadline[]>("/api/v1/academics/deadlines/"),
  });

  const taskActionMutation = useMutation({
    mutationFn: ({ taskId, eventType }: { taskId: string; eventType: string }) =>
      apiClient(`/api/v1/roadmap/tasks/${taskId}/event/`, {
        method: "POST",
        body: JSON.stringify({ event_type: eventType }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["daily-actions"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      queryClient.invalidateQueries({ queryKey: ["gap-summary"] });
      queryClient.invalidateQueries({ queryKey: ["student-skills"] });
    },
  });

  const isOnboardingIncomplete = onboarding && !onboarding.is_completed;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Career Dashboard</h2>
          <p className="text-sm text-muted-foreground mt-0.5">
            Your real-time career operating readiness and next priorities.
          </p>
        </div>

        {profile?.target_job_role_title && (
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border border-border bg-card text-xs">
            <span className="text-muted-foreground">Target Role:</span>
            <span className="font-semibold text-foreground">
              {profile.target_job_role_title}
            </span>
          </div>
        )}
      </div>

      {/* Onboarding Incomplete Banner */}
      {isOnboardingIncomplete && (
        <div className="p-4 rounded-xl border border-amber-300 dark:border-amber-900 bg-amber-50 dark:bg-amber-950/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div>
              <h4 className="text-sm font-semibold text-amber-900 dark:text-amber-200">
                Complete your career profile onboarding
              </h4>
              <p className="text-xs text-amber-800 dark:text-amber-300 mt-0.5">
                {onboarding.missing_required.length} required step
                {onboarding.missing_required.length > 1 ? "s" : ""} remaining to unlock full profile personalization.
              </p>
            </div>
          </div>
          <Link href="/onboarding">
            <Button size="sm" className="whitespace-nowrap">
              Resume Step {onboarding.current_step}
              <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Button>
          </Link>
        </div>
      )}

      {/* Main Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {/* Card 1: Job Readiness Score */}
        <Card
          title="Job Readiness Score"
          subtitle="Deterministic formula, explainable breakdown"
          action={
            <Link href="/skills">
              <Button size="sm" variant="outline">
                View Details
              </Button>
            </Link>
          }
        >
          <div className="space-y-4">
            <div className="flex items-baseline justify-between">
              <div>
                <span className="text-3xl font-black text-foreground">
                  {readiness ? readiness.score : 50}
                </span>
                <span className="text-muted-foreground font-semibold text-sm">/100</span>
              </div>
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
                {readiness?.confidence ? `${readiness.confidence} confidence` : "none"}
              </span>
            </div>
            <p className="text-xs text-muted-foreground leading-relaxed">
              {readiness?.explanation || "Neutral prior 50/100 for unmeasured components."}
            </p>
          </div>
        </Card>

        {/* Card 2: Skill Gaps */}
        <Card
          title="Skill Gap Matrix"
          subtitle="Required vs demonstrated ability"
          action={
            <Link href="/skills">
              <Button size="sm" variant="outline">
                Manage Skills
              </Button>
            </Link>
          }
        >
          <div className="space-y-3">
            <div className="flex items-baseline justify-between">
              <div>
                <span className="text-3xl font-black text-foreground">
                  {gapSummary?.match_score ?? 0}%
                </span>
                <span className="text-xs text-muted-foreground ml-1">Role Match</span>
              </div>
              <div className="text-right">
                <span className="text-xs font-bold text-destructive block">
                  {gapSummary?.critical ?? 0} Critical Gaps
                </span>
                <span className="text-[10px] text-muted-foreground">
                  {gapSummary?.high ?? 0} High Priority
                </span>
              </div>
            </div>
            <p className="text-xs text-muted-foreground leading-relaxed">
              Target: <strong className="text-foreground">{gapSummary?.role?.title || profile?.target_job_role_title || "None selected"}</strong>.
            </p>
          </div>
        </Card>

        {/* Card 3: Next Actions (What should I do next?) */}
        <Card
          title="Today's Priorities"
          subtitle={`Exactly 3 actions (${dailyData?.daily_study_minutes || 60}m window)`}
          action={
            <Link href="/roadmap">
              <Button size="sm" variant="outline">
                Full Roadmap
              </Button>
            </Link>
          }
        >
          {dailyData?.actions && dailyData.actions.length > 0 ? (
            <div className="space-y-3">
              {dailyData.actions.map((act) => (
                <div
                  key={act.task_id}
                  className="p-2.5 rounded-lg border border-border bg-background/60 hover:border-primary/40 transition-colors text-xs"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[10px] font-bold px-1.5 py-0.2 rounded bg-primary/10 text-primary">
                      #{act.priority_rank} Priority
                    </span>
                    <span className="text-[10px] text-muted-foreground font-mono">
                      {act.estimated_minutes} mins
                    </span>
                  </div>
                  <h4 className="font-semibold text-foreground line-clamp-1">{act.title}</h4>
                  <p className="text-[11px] text-muted-foreground mt-0.5 line-clamp-2">
                    {act.reason}
                  </p>
                  <div className="flex items-center justify-end gap-1.5 mt-2">
                    {act.status !== "in_progress" ? (
                      <button
                        onClick={() =>
                          taskActionMutation.mutate({
                            taskId: act.task_id,
                            eventType: "start",
                          })
                        }
                        disabled={taskActionMutation.isPending}
                        className="px-2 py-0.5 bg-primary/10 text-primary hover:bg-primary/20 rounded font-medium text-[10px]"
                      >
                        Start
                      </button>
                    ) : (
                      <button
                        onClick={() =>
                          taskActionMutation.mutate({
                            taskId: act.task_id,
                            eventType: "complete",
                          })
                        }
                        disabled={taskActionMutation.isPending}
                        className="px-2 py-0.5 bg-emerald-600 text-white hover:bg-emerald-700 rounded font-medium text-[10px]"
                      >
                        Complete
                      </button>
                    )}
                    <button
                      onClick={() =>
                        taskActionMutation.mutate({
                          taskId: act.task_id,
                          eventType: "skip",
                        })
                      }
                      disabled={taskActionMutation.isPending}
                      className="px-1.5 py-0.5 text-muted-foreground hover:bg-muted rounded text-[10px]"
                    >
                      Skip
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={Compass}
              title="No Actions Scheduled"
              description="Generate your personalized career execution roadmap based on your skill gaps."
            />
          )}
        </Card>
      </div>

      {/* Bottom Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Academic Deadlines */}
        <Card
          title="Upcoming Academic Deadlines"
          subtitle="Semester exams, assignments, and units"
          action={
            <Link href="/academics">
              <Button size="sm" variant="outline">
                Academic Hub
              </Button>
            </Link>
          }
        >
          {deadlines && deadlines.length > 0 ? (
            <div className="space-y-2.5">
              {deadlines.slice(0, 3).map((d) => (
                <div
                  key={`${d.type}-${d.id}`}
                  className="p-3 rounded-lg border border-border bg-background/50 flex items-center justify-between text-xs"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-1.5">
                      <span
                        className={`text-[9px] font-bold px-1.5 py-0.2 rounded uppercase ${
                          d.urgency === "critical"
                            ? "bg-destructive/15 text-destructive"
                            : d.urgency === "high"
                            ? "bg-amber-500/15 text-amber-500"
                            : "bg-blue-500/15 text-blue-500"
                        }`}
                      >
                        {d.days_remaining <= 0 ? "Due Today" : `${d.days_remaining}d left`}
                      </span>
                      <span className="font-semibold text-foreground line-clamp-1">{d.title}</span>
                    </div>
                    <p className="text-[11px] text-muted-foreground">{d.subject_name}</p>
                  </div>
                  <span className="text-[11px] font-mono text-muted-foreground shrink-0 ml-2">
                    {d.date}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={Calendar}
              title="No Upcoming Deadlines"
              description="Keep track of internal marks, assignments, and study schedules alongside your placement preparation."
            />
          )}
        </Card>

        {/* Profile Summary */}
        <Card
          title="Current Student Profile"
          subtitle="Saved educational and career preferences"
          action={
            <Link href="/profile">
              <Button size="sm" variant="outline">
                Edit Profile
              </Button>
            </Link>
          }
        >
          <div className="space-y-3 text-sm">
            <div className="flex justify-between py-1.5 border-b border-border">
              <span className="text-muted-foreground">College:</span>
              <span className="font-medium text-right">
                {profile?.college_name_override || "Not provided"}
              </span>
            </div>
            <div className="flex justify-between py-1.5 border-b border-border">
              <span className="text-muted-foreground">Degree / Course:</span>
              <span className="font-medium">
                {profile?.course ? `${profile.course} (${profile.branch || "General"})` : "Not provided"}
              </span>
            </div>
            <div className="flex justify-between py-1.5 border-b border-border">
              <span className="text-muted-foreground">Academic Year:</span>
              <span className="font-medium">
                {profile?.current_year ? `Year ${profile.current_year}` : "Not provided"}
              </span>
            </div>
            <div className="flex justify-between py-1.5 border-b border-border">
              <span className="text-muted-foreground">Daily Study Time:</span>
              <span className="font-medium">
                {profile?.daily_study_minutes ? `${profile.daily_study_minutes} minutes/day` : "Not provided"}
              </span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-muted-foreground">Work Mode Preference:</span>
              <span className="font-medium capitalize">
                {profile?.preferred_work_mode || "Any"}
              </span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
