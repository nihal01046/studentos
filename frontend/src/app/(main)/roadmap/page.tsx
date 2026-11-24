"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  Compass,
  CheckCircle2,
  Clock,
  Play,
  RotateCcw,
  Sparkles,
  Calendar,
  AlertCircle,
  ChevronDown,
  ChevronRight,
  Flame,
  FastForward,
} from "lucide-react";

interface RoadmapTask {
  id: string;
  title: string;
  description: string;
  estimated_minutes: number;
  skill_slug: string;
  order: number;
  status: "pending" | "in_progress" | "completed" | "skipped";
  scheduled_date?: string;
  completed_at?: string;
}

interface RoadmapMilestone {
  id: string;
  title: string;
  skill_name: string;
  order: number;
  target_month: number;
  target_level: number;
  status: "pending" | "in_progress" | "completed";
  tasks: RoadmapTask[];
}

interface RoadmapData {
  id: string;
  title: string;
  role_title: string;
  is_active: boolean;
  target_completion_date?: string;
  total_estimated_hours: string;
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
      alert("Roadmap regenerated from latest skill gap analysis.");
    },
  });

  const taskEventMutation = useMutation({
    mutationFn: ({ taskId, eventType }: { taskId: string; eventType: string }) =>
      apiClient(`/api/v1/roadmap/tasks/${taskId}/event/`, {
        method: "POST",
        body: JSON.stringify({ event_type: eventType }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["roadmap"] });
      queryClient.invalidateQueries({ queryKey: ["daily-actions"] });
      queryClient.invalidateQueries({ queryKey: ["student-skills"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      queryClient.invalidateQueries({ queryKey: ["gaps"] });
    },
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
  const completedTasks = milestones.reduce(
    (acc, m) => acc + m.tasks.filter((t) => t.status === "completed").length,
    0
  );
  const totalTasks = milestones.reduce((acc, m) => acc + m.tasks.length, 0);
  const progressPercent = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;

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
              ({completedTasks}/{totalTasks} tasks)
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
          <span className="text-xs text-muted-foreground block font-medium">Total Workload</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-2xl font-black text-foreground">
              {roadmap?.total_estimated_hours || "0.0"}
            </span>
            <span className="text-xs text-muted-foreground">estimated hours</span>
          </div>
          <p className="text-[11px] text-muted-foreground mt-1.5">
            Sized to your daily study schedule.
          </p>
        </div>

        <div className="p-4 rounded-xl border border-border bg-card shadow-sm">
          <span className="text-xs text-muted-foreground block font-medium">Target Timeline</span>
          <div className="flex items-baseline gap-1 mt-1">
            <span className="text-2xl font-black text-foreground">
              {milestones.length > 0 ? `${Math.max(...milestones.map((m) => m.target_month))} Months` : "4 Months"}
            </span>
          </div>
          <p className="text-[11px] text-muted-foreground mt-1.5">
            Target Completion: {roadmap?.target_completion_date || "120 days"}
          </p>
        </div>
      </div>

      {/* Milestones & Tasks Timeline */}
      <div className="space-y-4">
        <h2 className="text-base font-bold text-foreground">Milestones & Actionable Work Units</h2>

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
              {/* Milestone Accordion Header */}
              <div
                onClick={() => toggleMilestone(milestone.id)}
                className="p-4 flex items-center justify-between cursor-pointer select-none"
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold ${
                      milestoneDone
                        ? "bg-emerald-500 text-white"
                        : milestone.status === "in_progress"
                        ? "bg-primary text-primary-foreground"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {milestoneDone ? <CheckCircle2 className="w-4 h-4" /> : idx + 1}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-foreground">{milestone.title}</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-muted text-muted-foreground font-semibold">
                        Month {milestone.target_month}
                      </span>
                    </div>
                    <span className="text-xs text-muted-foreground">
                      Target competency: <strong>{milestone.target_level}%</strong> &bull; {milestone.tasks.length} tasks
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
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
                  {isExpanded ? (
                    <ChevronDown className="w-4 h-4 text-muted-foreground" />
                  ) : (
                    <ChevronRight className="w-4 h-4 text-muted-foreground" />
                  )}
                </div>
              </div>

              {/* Tasks List */}
              {isExpanded && (
                <div className="px-4 pb-4 pt-1 space-y-2.5 border-t border-border/50">
                  {milestone.tasks.map((task) => (
                    <div
                      key={task.id}
                      className={`p-3 rounded-lg border flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs transition-colors ${
                        task.status === "completed"
                          ? "border-emerald-500/20 bg-emerald-500/[0.03] text-muted-foreground"
                          : task.status === "in_progress"
                          ? "border-primary/40 bg-primary/[0.03]"
                          : task.status === "skipped"
                          ? "border-border/40 bg-muted/20 opacity-60"
                          : "border-border bg-background/50 hover:border-border/80"
                      }`}
                    >
                      <div className="space-y-1 max-w-xl">
                        <div className="flex items-center gap-2">
                          {task.status === "completed" && (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                          )}
                          <span
                            className={`font-semibold ${
                              task.status === "completed"
                                ? "line-through text-muted-foreground"
                                : "text-foreground"
                            }`}
                          >
                            {task.title}
                          </span>
                          <span className="text-[10px] text-muted-foreground font-mono flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {task.estimated_minutes}m
                          </span>
                        </div>
                        <p className="text-[11px] text-muted-foreground leading-relaxed">
                          {task.description}
                        </p>
                      </div>

                      {/* Action buttons */}
                      <div className="flex items-center gap-1.5 shrink-0 self-end sm:self-center">
                        {task.status !== "completed" && (
                          <>
                            {task.status !== "in_progress" ? (
                              <button
                                onClick={() =>
                                  taskEventMutation.mutate({ taskId: task.id, eventType: "start" })
                                }
                                disabled={taskEventMutation.isPending}
                                className="px-2.5 py-1 bg-primary/10 text-primary hover:bg-primary/20 rounded font-medium text-[11px] flex items-center gap-1"
                              >
                                <Play className="w-3 h-3" /> Start
                              </button>
                            ) : (
                              <button
                                onClick={() =>
                                  taskEventMutation.mutate({
                                    taskId: task.id,
                                    eventType: "complete",
                                  })
                                }
                                disabled={taskEventMutation.isPending}
                                className="px-2.5 py-1 bg-emerald-600 text-white hover:bg-emerald-700 rounded font-medium text-[11px] flex items-center gap-1"
                              >
                                <CheckCircle2 className="w-3 h-3" /> Done
                              </button>
                            )}

                            <button
                              onClick={() =>
                                taskEventMutation.mutate({ taskId: task.id, eventType: "skip" })
                              }
                              disabled={taskEventMutation.isPending}
                              className="px-2 py-1 text-muted-foreground hover:bg-muted rounded text-[11px] flex items-center gap-1"
                            >
                              <FastForward className="w-3 h-3" /> Skip
                            </button>
                          </>
                        )}
                        {task.status === "completed" && (
                          <span className="text-[10px] text-emerald-600 font-bold uppercase tracking-wider">
                            Verified
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
