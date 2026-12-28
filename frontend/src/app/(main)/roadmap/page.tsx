"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  CheckCircle2,
  Play,
  RotateCcw,
  ChevronDown,
  ChevronRight,
} from "lucide-react";

import { SkillStudyNotesPanel } from "@/components/roadmap/SkillStudyNotesPanel";
import { StudyNotesLibrary } from "@/components/roadmap/StudyNotesLibrary";
import type { StudyNote, StudyStage } from "@/components/roadmap/types";

interface RoadmapMilestone {
  id: string;
  title: string;
  skill_name: string;
  skill_slug?: string | null;
  order: number;
  target_month: number;
  target_level: number;
  status: "pending" | "in_progress" | "completed";
  current_level?: number;
  gap_points?: number;
  completed_stages?: number;
  total_stages?: number;
  progress_percent?: number;
  stages?: StudyStage[];
  study_notes?: StudyNote | null;
}

interface RoadmapData {
  id: string;
  title: string;
  role_title: string;
  is_active: boolean;
  milestones: RoadmapMilestone[];
}

export default function RoadmapPage() {
  const queryClient = useQueryClient();
  const [expandedMilestones, setExpandedMilestones] = useState<Record<string, boolean>>({});

  const { data: roadmap, isLoading } = useQuery<RoadmapData>({
    queryKey: ["roadmap"],
    queryFn: () => apiClient<RoadmapData>("/api/v1/roadmap/"),
  });

  const regenerateMutation = useMutation({
    mutationFn: () =>
      apiClient("/api/v1/roadmap/generate/", {
        method: "POST",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadmap"] });
      queryClient.invalidateQueries({ queryKey: ["daily-actions"] });
    },
  });

  const invalidateProgressQueries = () => {
    queryClient.invalidateQueries({ queryKey: ["roadmap"] });
    queryClient.invalidateQueries({ queryKey: ["daily-actions"] });
    queryClient.invalidateQueries({ queryKey: ["student-skills"] });
    queryClient.invalidateQueries({ queryKey: ["readiness"] });
    queryClient.invalidateQueries({ queryKey: ["readiness-history"] });
    queryClient.invalidateQueries({ queryKey: ["gaps"] });
    queryClient.invalidateQueries({ queryKey: ["gap-summary"] });
  };

  const milestoneActionMutation = useMutation({
    mutationFn: ({
      milestoneId,
      action,
    }: {
      milestoneId: string;
      action: "start" | "complete" | "reopen";
    }) =>
      apiClient(`/api/v1/roadmap/milestones/${milestoneId}/event/`, {
        method: "POST",
        body: JSON.stringify({ action }),
      }),
    onSuccess: invalidateProgressQueries,
  });

  const stageToggleMutation = useMutation({
    mutationFn: ({ taskId, completed }: { taskId: string; completed: boolean }) =>
      apiClient(`/api/v1/roadmap/tasks/${taskId}/event/`, {
        method: "POST",
        body: JSON.stringify({ event_type: completed ? "complete" : "reopen" }),
      }),
    onSuccess: invalidateProgressQueries,
  });

  const toggleMilestone = (id: string) => {
    setExpandedMilestones((prev) => ({
      ...prev,
      [id]: prev[id] === undefined ? false : !prev[id],
    }));
  };

  if (isLoading) {
    return (
      <div className="py-16 text-center text-sm text-muted-foreground">
        Loading career roadmap...
      </div>
    );
  }

  const milestones = roadmap?.milestones || [];
  const completedMilestones = milestones.filter((m) => m.status === "completed").length;
  const inProgressMilestones = milestones.filter((m) => m.status === "in_progress").length;
  const progressPercent =
    milestones.length > 0 ? Math.round((completedMilestones / milestones.length) * 100) : 0;

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-foreground">
              {roadmap?.title || "Career Roadmap"}
            </h1>
            <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-primary/10 text-primary">
              Phase 3 Live
            </span>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Deterministic milestones generated directly from your target skill gaps.
          </p>
        </div>

        <button
          onClick={() => regenerateMutation.mutate()}
          disabled={regenerateMutation.isPending}
          className="flex items-center gap-2 px-3.5 py-2 bg-secondary text-secondary-foreground text-xs font-semibold rounded-lg hover:bg-secondary/80 transition-colors disabled:opacity-50"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          {regenerateMutation.isPending ? "Generating..." : "Re-align with Gaps"}
        </button>
      </div>

      {/* Progress & Metrics Summary */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-4 rounded-xl border border-border bg-card shadow-sm">
          <span className="text-xs text-muted-foreground block font-medium">Roadmap Progress</span>
          <div className="flex items-baseline gap-2 mt-1">
            <span className="text-2xl font-black text-foreground">{progressPercent}%</span>
            <span className="text-xs text-muted-foreground">
              ({completedMilestones}/{milestones.length} skills)
            </span>
          </div>
          <div className="w-full bg-muted h-1.5 rounded-full mt-2 overflow-hidden">
            <div
              className="bg-primary h-full transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        <div className="p-4 rounded-xl border border-border bg-card shadow-sm">
          <span className="text-xs text-muted-foreground block font-medium">Skill Milestones</span>
          <div className="flex flex-wrap items-baseline gap-x-1.5 gap-y-0.5 mt-1">
            <span className="text-2xl font-black text-foreground">
              {completedMilestones}/{milestones.length}
            </span>
            <span className="text-xs text-muted-foreground">milestones completed</span>
          </div>
          <p className="text-[11px] text-muted-foreground mt-1.5">
            {inProgressMilestones} currently in progress
          </p>
        </div>

        <div className="p-4 rounded-xl border border-border bg-card shadow-sm">
          <span className="text-xs text-muted-foreground block font-medium">Target Role</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-lg sm:text-xl font-black text-foreground break-words">
              {roadmap?.role_title || "Not set"}
            </span>
          </div>
          <p className="text-[11px] text-muted-foreground mt-1.5">
            Study via written notes &amp; practice projects
          </p>
        </div>
      </div>

      {regenerateMutation.isSuccess && (
        <div
          role="status"
          className="rounded-lg border border-green-300 dark:border-green-800 bg-green-50 dark:bg-green-950/30 px-4 py-2.5 text-xs font-medium text-[#166534] dark:text-[#4ADE80]"
        >
          Roadmap regenerated from your latest skill gap analysis and written study notes curriculum.
        </div>
      )}
      {regenerateMutation.isError && (
        <div
          role="alert"
          className="rounded-lg border border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-950/30 px-4 py-2.5 text-xs font-medium text-[#B91C1C] dark:text-[#FCA5A5]"
        >
          Could not regenerate roadmap right now. Please try again.
        </div>
      )}
      {(milestoneActionMutation.isError || stageToggleMutation.isError) && (
        <div
          role="alert"
          className="rounded-lg border border-red-300 dark:border-red-800 bg-red-50 dark:bg-red-950/30 px-4 py-2.5 text-xs font-medium text-[#B91C1C] dark:text-[#FCA5A5]"
        >
          Could not save milestone progress right now. Please try again.
        </div>
      )}

      {/* Milestones & Tasks Timeline */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-bold text-foreground">Milestones &amp; Written Study Notes</h2>
          <span className="text-xs text-muted-foreground">
            Study via structured notes, key concepts &amp; practice projects
          </span>
        </div>

        {milestones.map((milestone, idx) => {
          const isExpanded = expandedMilestones[milestone.id] !== false; // expanded by default
          const milestoneDone = milestone.status === "completed";

          return (
            <div
              key={milestone.id}
              className={`rounded-xl border transition-all ${
                milestoneDone
                  ? "border-emerald-500/30 bg-emerald-500/[0.02]"
                  : milestone.status === "in_progress"
                  ? "border-primary/40 bg-card shadow-sm"
                  : "border-border bg-card/60"
              }`}
            >
              {/* Milestone Header (Accordion Toggle + Direct Completion Controls) */}
              <div className="p-4 flex flex-wrap items-start sm:items-center justify-between gap-3">
                <button
                  type="button"
                  aria-expanded={isExpanded}
                  onClick={() => toggleMilestone(milestone.id)}
                  className="flex items-start sm:items-center gap-3 min-w-0 flex-1 text-left cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] rounded-lg"
                >
                  <div
                    className={`w-7 h-7 shrink-0 rounded-lg flex items-center justify-center text-xs font-bold ${
                      milestoneDone
                        ? "bg-emerald-500 text-white"
                        : milestone.status === "in_progress"
                        ? "bg-primary text-primary-foreground"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {milestoneDone ? <CheckCircle2 className="w-4 h-4" /> : idx + 1}
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-foreground">{milestone.title}</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-muted text-muted-foreground font-semibold">
                        Step {milestone.order}
                      </span>
                      {milestoneDone && (
                        <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-green-50 dark:bg-green-950/40 text-[#166534] dark:text-[#4ADE80] border border-green-300 dark:border-green-800">
                          Completed
                        </span>
                      )}
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-muted-foreground">
                      <span>
                        Competency: <strong>{milestone.current_level ?? 0}%</strong> &rarr;{" "}
                        <strong>{milestone.target_level}%</strong>
                      </span>
                      {milestone.total_stages !== undefined && milestone.total_stages > 0 && (
                        <span>
                          &bull; {milestone.completed_stages ?? 0}/{milestone.total_stages} sections ({milestone.progress_percent ?? 0}%)
                        </span>
                      )}
                    </div>
                  </div>
                </button>

                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  {milestone.status === "pending" && (
                    <button
                      type="button"
                      disabled={milestoneActionMutation.isPending}
                      onClick={() =>
                        milestoneActionMutation.mutate({
                          milestoneId: milestone.id,
                          action: "start",
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-primary/10 hover:bg-primary/20 px-2.5 py-1 text-[11px] font-semibold text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] disabled:opacity-50"
                    >
                      <Play className="w-3 h-3" aria-hidden="true" />
                      Start
                    </button>
                  )}

                  {milestone.status !== "completed" ? (
                    <button
                      type="button"
                      disabled={milestoneActionMutation.isPending}
                      onClick={() =>
                        milestoneActionMutation.mutate({
                          milestoneId: milestone.id,
                          action: "complete",
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-[#4338CA] hover:bg-indigo-800 dark:bg-[#A5B4FC] dark:hover:bg-indigo-300 px-2.5 py-1 text-[11px] font-semibold text-white dark:text-[#0F172A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] disabled:opacity-50"
                    >
                      <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                      Mark Completed
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={milestoneActionMutation.isPending}
                      onClick={() =>
                        milestoneActionMutation.mutate({
                          milestoneId: milestone.id,
                          action: "reopen",
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg border border-border bg-background hover:bg-muted px-2.5 py-1 text-[11px] font-medium text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA] disabled:opacity-50"
                    >
                      <RotateCcw className="w-3 h-3" aria-hidden="true" />
                      Reopen
                    </button>
                  )}

                  <span
                    className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${
                      milestoneDone
                        ? "bg-emerald-500/15 text-emerald-500"
                        : milestone.status === "in_progress"
                        ? "bg-primary/15 text-primary"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {milestone.status.replace("_", " ")}
                  </span>

                  <button
                    type="button"
                    aria-expanded={isExpanded}
                    aria-label={isExpanded ? `Collapse ${milestone.title}` : `Expand ${milestone.title}`}
                    onClick={() => toggleMilestone(milestone.id)}
                    className="rounded-md p-1 text-muted-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#4338CA]"
                  >
                    {isExpanded ? (
                      <ChevronDown className="w-4 h-4" aria-hidden="true" />
                    ) : (
                      <ChevronRight className="w-4 h-4" aria-hidden="true" />
                    )}
                  </button>
                </div>
              </div>

              {/* Written Study Notes */}
              {isExpanded && (
                <div className="px-4 pb-4 pt-3 border-t border-border/50">
                  <SkillStudyNotesPanel
                    studyNotes={milestone.study_notes}
                    skillName={milestone.skill_name}
                    defaultExpanded={idx === 0}
                    stages={milestone.stages}
                    onToggleStage={(taskId, completed) =>
                      stageToggleMutation.mutate({ taskId, completed })
                    }
                    isUpdatingStage={
                      stageToggleMutation.isPending || milestoneActionMutation.isPending
                    }
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Complete 61-Skill Study Notes Catalog */}
      <StudyNotesLibrary />
    </div>
  );
}
