"use client";

import React, { useState, useEffect } from "react";
import {
  Flame,
  TrendingUp,
  Clock,
  CheckCircle2,
  Calendar,
  Sparkles,
  RefreshCw,
  PlusCircle,
  Activity,
  Award,
  BarChart3,
  ChevronRight,
  ShieldAlert,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api";

interface StreakData {
  current_streak: number;
  longest_streak: number;
  total_active_days: number;
  last_active_date: string | null;
}

interface VelocityData {
  velocity_7d: {
    tasks_completed: number;
    minutes_studied: number;
    dsa_solved: number;
  };
  velocity_30d: {
    tasks_completed: number;
    minutes_studied: number;
    dsa_solved: number;
  };
  completion_rate_pct: number;
  readiness_delta: number;
  pacing_status: string;
  trajectory_note: string;
}

interface AnalyticsOverview {
  streaks: StreakData;
  velocity: VelocityData;
  current_readiness: {
    score: number;
    confidence: string;
  };
}

interface DailyRollup {
  id: string;
  date: string;
  tasks_completed: number;
  tasks_skipped: number;
  minutes_studied: number;
  dsa_problems_solved: number;
  interviews_completed: number;
  readiness_score: number | null;
}

function getAnalyticsError(err: any, fallback: string): string {
  if (err?.error?.message) return err.error.message;
  if (err?.message) return err.message;
  return fallback;
}

export default function AnalyticsPage() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [activity, setActivity] = useState<DailyRollup[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [logError, setLogError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [loggingActivity, setLoggingActivity] = useState(false);
  const [showLogModal, setShowLogModal] = useState(false);

  // Quick log form state
  const [minutesInput, setMinutesInput] = useState<number>(45);
  const [tasksInput, setTasksInput] = useState<number>(1);
  const [dsaInput, setDsaInput] = useState<number>(0);

  useEffect(() => {
    void fetchData();
  }, []);

  useEffect(() => {
    if (!showLogModal) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setShowLogModal(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [showLogModal]);

  const fetchData = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const [overviewData, activityData] = await Promise.all([
        apiClient<AnalyticsOverview>("/api/v1/analytics/overview/"),
        apiClient<DailyRollup[]>("/api/v1/analytics/activity/?days=30"),
      ]);
      setOverview(overviewData);
      setActivity(Array.isArray(activityData) ? activityData : []);
    } catch (err: any) {
      setErrorMsg(getAnalyticsError(err, "Failed to load analytics data."));
    } finally {
      setLoading(false);
    }
  };

  const handleLogActivity = async (e: React.FormEvent) => {
    e.preventDefault();
    const mins = Number(minutesInput);
    const tasks = Number(tasksInput);
    const dsa = Number(dsaInput);

    if (!Number.isFinite(mins) || mins < 0 || !Number.isFinite(tasks) || tasks < 0 || !Number.isFinite(dsa) || dsa < 0) {
      setLogError("Study minutes, tasks completed, and DSA problems must be non-negative numbers.");
      return;
    }

    setLoggingActivity(true);
    setLogError(null);
    setStatusMsg(null);
    try {
      await apiClient("/api/v1/analytics/log-activity/", {
        method: "POST",
        body: JSON.stringify({
          minutes_studied: mins,
          tasks_completed: tasks,
          dsa_solved: dsa,
        }),
      });
      setShowLogModal(false);
      setStatusMsg(`Logged ${mins} minutes, ${tasks} task(s), and ${dsa} DSA problem(s).`);
      await fetchData();
    } catch (err: any) {
      setLogError(getAnalyticsError(err, "Failed to record study session."));
    } finally {
      setLoggingActivity(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center" role="status" aria-live="polite">
        <RefreshCw className="h-8 w-8 animate-spin text-primary" />
        <span className="ml-2 text-sm text-muted-foreground">Loading analytics...</span>
      </div>
    );
  }

  const streaks = overview?.streaks;
  const velocity = overview?.velocity;
  const readiness = overview?.current_readiness;

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight">Analytics &amp; Execution Velocity</h1>
            <Badge variant="outline">Computed Rollups</Badge>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Deterministic progress rollups, streak tracking, velocity metrics, and placement readiness pacing.
          </p>
        </div>

        <Button
          onClick={() => {
            setLogError(null);
            setShowLogModal(true);
          }}
          size="sm"
          className="gap-1.5 self-start sm:self-auto"
        >
          <PlusCircle className="h-4 w-4" />
          Log Study Session
        </Button>
      </div>

      {errorMsg && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 dark:border-red-900 p-3.5 text-sm text-red-800 dark:text-red-300"
        >
          <ShieldAlert className="h-4 w-4 mt-0.5 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {statusMsg && (
        <div
          role="status"
          className="flex items-start gap-2.5 rounded-lg border border-green-300 bg-green-50 dark:bg-green-950/30 dark:border-green-900 p-3.5 text-sm text-green-800 dark:text-green-300"
        >
          <CheckCircle2 className="h-4 w-4 mt-0.5 flex-shrink-0" />
          <span>{statusMsg}</span>
        </div>
      )}

      {/* Top 4 KPI Metric Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* Card 1: Streak */}
        <Card className="bg-gradient-to-br from-amber-500/5 to-transparent border-amber-500/20">
          <CardContent className="pt-4 pb-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-muted-foreground">Study Streak</span>
              <div className="p-2 rounded-lg bg-amber-500/10 text-amber-600">
                <Flame className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-3xl font-black text-amber-600">
                {streaks?.current_streak ?? 0}
              </span>
              <span className="text-xs text-muted-foreground">days current</span>
            </div>
            <div className="mt-2 flex items-center justify-between text-xs text-muted-foreground border-t pt-2">
              <span>Longest: {streaks?.longest_streak ?? 0}d</span>
              <span>Total Active: {streaks?.total_active_days ?? 0}d</span>
            </div>
          </CardContent>
        </Card>

        {/* Card 2: 7-Day Velocity */}
        <Card className="bg-gradient-to-br from-blue-500/5 to-transparent border-blue-500/20">
          <CardContent className="pt-4 pb-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-muted-foreground">7-Day Study Time</span>
              <div className="p-2 rounded-lg bg-blue-500/10 text-blue-600">
                <Clock className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-3xl font-black text-blue-600">
                {velocity?.velocity_7d.minutes_studied ?? 0}
              </span>
              <span className="text-xs text-muted-foreground">minutes logged</span>
            </div>
            <div className="mt-2 flex items-center justify-between text-xs text-muted-foreground border-t pt-2">
              <span>Tasks: {velocity?.velocity_7d.tasks_completed ?? 0}</span>
              <span>DSA Solved: {velocity?.velocity_7d.dsa_solved ?? 0}</span>
            </div>
          </CardContent>
        </Card>

        {/* Card 3: Task Completion Rate */}
        <Card className="bg-gradient-to-br from-emerald-500/5 to-transparent border-emerald-500/20">
          <CardContent className="pt-4 pb-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-muted-foreground">Execution Rate</span>
              <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-600">
                <CheckCircle2 className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-3xl font-black text-emerald-600">
                {velocity?.completion_rate_pct ?? 100}%
              </span>
              <span className="text-xs text-muted-foreground">completed</span>
            </div>
            <div className="mt-2 text-xs text-muted-foreground border-t pt-2 truncate">
              {velocity?.velocity_30d.tasks_completed ?? 0} tasks finished (30d)
            </div>
          </CardContent>
        </Card>

        {/* Card 4: Readiness Trajectory */}
        <Card className="bg-gradient-to-br from-purple-500/5 to-transparent border-purple-500/20">
          <CardContent className="pt-4 pb-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-muted-foreground">Readiness Score</span>
              <div className="p-2 rounded-lg bg-purple-500/10 text-purple-600">
                <TrendingUp className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="text-3xl font-black text-purple-600">
                {readiness?.score ?? 50}/100
              </span>
              <span className="text-xs text-muted-foreground">
                ({readiness?.confidence ?? "low"} conf)
              </span>
            </div>
            <div className="mt-2 flex items-center justify-between text-xs text-muted-foreground border-t pt-2">
              <span>Delta: {velocity?.readiness_delta ? `+${velocity.readiness_delta} pts` : "Steady"}</span>
              <Badge variant="outline" className="text-xs scale-90 -mr-1">
                {velocity?.pacing_status || "Active"}
              </Badge>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Trajectory Banner */}
      <div className="rounded-lg bg-primary/5 border border-primary/20 p-4">
        <div className="flex items-start gap-3">
          <Sparkles className="h-5 w-5 text-primary mt-0.5 flex-shrink-0" />
          <div>
            <h4 className="text-sm font-bold text-foreground">
              Placement Momentum Assessment: {velocity?.pacing_status}
            </h4>
            <p className="text-xs text-muted-foreground mt-1 leading-relaxed">
              {velocity?.trajectory_note}
            </p>
          </div>
        </div>
      </div>

      {/* 30-Day Activity Heatmap Matrix */}
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base font-bold flex items-center gap-2">
              <Calendar className="h-4 w-4 text-primary" />
              30-Day Activity & Consistency Matrix
            </CardTitle>
            <span className="text-xs text-muted-foreground">
              {activity.length} active day(s) recorded
            </span>
          </div>
        </CardHeader>
        <CardContent>
          {activity.length > 0 ? (
            <div className="space-y-3">
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2">
                {activity.slice(-18).map((rollup) => (
                  <div
                    key={rollup.id}
                    className="rounded-lg border p-2.5 text-center transition-all hover:border-blue-400 bg-card"
                  >
                    <div className="text-xs font-semibold text-muted-foreground">
                      {new Date(rollup.date).toLocaleDateString(undefined, {
                        month: "short",
                        day: "numeric",
                      })}
                    </div>
                    <div className="mt-1 text-lg font-bold text-foreground">
                      {rollup.minutes_studied}m
                    </div>
                    <div className="flex items-center justify-center gap-2 text-xs text-muted-foreground mt-1">
                      <span>✓ {rollup.tasks_completed}</span>
                      {rollup.dsa_problems_solved > 0 && (
                        <span className="text-purple-600 font-medium">
                          ⚡ {rollup.dsa_problems_solved}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="text-center py-8 text-sm text-muted-foreground border border-dashed rounded-lg">
              No activity logs recorded yet. Log your first study session to start your streak.
            </div>
          )}
        </CardContent>
      </Card>

      {/* 30-Day vs 7-Day Velocity Breakdown */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-bold flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-emerald-600" />
              Recent 7-Day Velocity Metrics
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">Roadmap Tasks Executed</span>
              <span className="font-bold text-foreground">{velocity?.velocity_7d.tasks_completed ?? 0} tasks</span>
            </div>
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">Total Study Minutes</span>
              <span className="font-bold text-foreground">{velocity?.velocity_7d.minutes_studied ?? 0} mins</span>
            </div>
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">DSA Challenges Solved</span>
              <span className="font-bold text-foreground">{velocity?.velocity_7d.dsa_solved ?? 0} solved</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Daily Average Pacing</span>
              <span className="font-bold text-blue-600">
                {Math.round((velocity?.velocity_7d.minutes_studied ?? 0) / 7)} mins/day
              </span>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base font-bold flex items-center gap-2">
              <Award className="h-4 w-4 text-purple-600" />
              Monthly Consistency & Pacing Signals
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">30-Day Tasks Completed</span>
              <span className="font-bold text-foreground">{velocity?.velocity_30d.tasks_completed ?? 0} tasks</span>
            </div>
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">30-Day Study Time</span>
              <span className="font-bold text-foreground">{velocity?.velocity_30d.minutes_studied ?? 0} mins</span>
            </div>
            <div className="flex items-center justify-between border-b pb-2">
              <span className="text-muted-foreground">Execution Reliability</span>
              <span className="font-bold text-emerald-600">{velocity?.completion_rate_pct ?? 100}%</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Readiness Momentum</span>
              <span className="font-bold text-purple-600">{velocity?.pacing_status}</span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Quick Activity Logger Modal */}
      {showLogModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="log-activity-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
        >
          <Card className="w-full max-w-md bg-card shadow-xl">
            <CardHeader className="pb-3 border-b border-border">
              <div className="flex items-center justify-between">
                <CardTitle id="log-activity-title" className="text-base font-bold">
                  Log Study Session Activity
                </CardTitle>
                <button
                  type="button"
                  aria-label="Close activity logger"
                  onClick={() => setShowLogModal(false)}
                  className="text-muted-foreground hover:text-foreground text-sm font-bold px-2 py-1 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                >
                  ✕
                </button>
              </div>
            </CardHeader>
            <CardContent className="pt-4">
              <form onSubmit={handleLogActivity} className="space-y-4">
                {logError && (
                  <div
                    role="alert"
                    className="rounded-md border border-red-300 bg-red-50 dark:bg-red-950/30 p-2.5 text-xs text-red-800 dark:text-red-300"
                  >
                    {logError}
                  </div>
                )}
                <div>
                  <label htmlFor="log-minutes" className="text-xs font-semibold text-muted-foreground">
                    Minutes Studied Today
                  </label>
                  <input
                    id="log-minutes"
                    type="number"
                    min="0"
                    max="720"
                    value={minutesInput}
                    onChange={(e) => setMinutesInput(Number(e.target.value))}
                    className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                    required
                  />
                </div>

                <div>
                  <label htmlFor="log-tasks" className="text-xs font-semibold text-muted-foreground">
                    Roadmap Tasks Completed
                  </label>
                  <input
                    id="log-tasks"
                    type="number"
                    min="0"
                    max="50"
                    value={tasksInput}
                    onChange={(e) => setTasksInput(Number(e.target.value))}
                    className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>

                <div>
                  <label htmlFor="log-dsa" className="text-xs font-semibold text-muted-foreground">
                    DSA Problems Practiced
                  </label>
                  <input
                    id="log-dsa"
                    type="number"
                    min="0"
                    max="50"
                    value={dsaInput}
                    onChange={(e) => setDsaInput(Number(e.target.value))}
                    className="mt-1 w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                  />
                </div>

                <div className="flex items-center justify-end gap-2 pt-2 border-t border-border">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setShowLogModal(false)}
                  >
                    Cancel
                  </Button>
                  <Button type="submit" size="sm" disabled={loggingActivity}>
                    {loggingActivity ? "Saving..." : "Record Activity"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
