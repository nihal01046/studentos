"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import {
  Target,
  Sparkles,
  AlertCircle,
  CheckCircle2,
  TrendingUp,
  Award,
  Layers,
  ChevronRight,
  Plus,
  Save,
  HelpCircle,
} from "lucide-react";

interface SkillItem {
  id: string;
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

  // Queries
  const { data: mySkills, isLoading: loadingSkills } = useQuery<StudentSkill[]>({
    queryKey: ["student-skills"],
    queryFn: () => apiClient<StudentSkill[]>("/api/v1/skills/mine/"),
  });

  const { data: refSkills } = useQuery<SkillItem[]>({
    queryKey: ["ref-skills"],
    queryFn: () => apiClient<SkillItem[]>("/api/v1/profile/reference/skills/"),
  });

  const { data: jobRoles } = useQuery<JobRole[]>({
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

  const { data: readiness, isLoading: loadingReadiness } = useQuery<ReadinessData>({
    queryKey: ["readiness"],
    queryFn: () => apiClient<ReadinessData>("/api/v1/readiness/"),
  });

  // Local state for skill edits
  const [editSkills, setEditSkills] = useState<Record<string, { level: number; provenance: string }>>({});
  const [newSkillSlug, setNewSkillSlug] = useState("");

  const updateSkillsMutation = useMutation({
    mutationFn: (skillsPayload: any) =>
      apiClient("/api/v1/skills/mine/", {
        method: "PUT",
        body: JSON.stringify({ skills: skillsPayload }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["student-skills"] });
      queryClient.invalidateQueries({ queryKey: ["gaps"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      alert("Skills updated successfully.");
    },
  });

  const setGoalMutation = useMutation({
    mutationFn: (roleSlug: string) =>
      apiClient("/api/v1/careers/goal/", {
        method: "PUT",
        body: JSON.stringify({ role_slug: roleSlug }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["gaps"] });
      queryClient.invalidateQueries({ queryKey: ["readiness"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  const snapshotMutation = useMutation({
    mutationFn: () =>
      apiClient("/api/v1/readiness/snapshot/", {
        method: "POST",
      }),
    onSuccess: () => {
      alert("Today's readiness snapshot saved successfully.");
      queryClient.invalidateQueries({ queryKey: ["readiness-history"] });
    },
  });

  const handleLevelChange = (slug: string, level: number, currentProv: string) => {
    setEditSkills((prev) => ({
      ...prev,
      [slug]: { level, provenance: prev[slug]?.provenance || currentProv || "self" },
    }));
  };

  const handleSaveAllSkills = () => {
    const currentList = mySkills || [];
    const payload = currentList.map((s) => {
      const edit = editSkills[s.skill.slug];
      return {
        skill_slug: s.skill.slug,
        level: edit !== undefined ? edit.level : s.level,
        provenance: edit?.provenance || s.provenance,
      };
    });

    if (newSkillSlug) {
      payload.push({
        skill_slug: newSkillSlug,
        level: editSkills[newSkillSlug]?.level || 50,
        provenance: editSkills[newSkillSlug]?.provenance || "self",
      });
    }

    updateSkillsMutation.mutate(payload);
  };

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
            onClick={() => setActiveTab("readiness")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-colors ${
              activeTab === "readiness"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Readiness ({readiness?.score || 50}/100)
          </button>
        </div>
      </div>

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
                onClick={handleSaveAllSkills}
                disabled={updateSkillsMutation.isPending}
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
                  const discount = s.provenance === "self" ? 0.85 : 1.0;
                  const effective = Math.round(currentLevel * discount);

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
                        <div className="text-right">
                          <span className="text-xs font-bold text-foreground">{currentLevel}%</span>
                          {s.provenance === "self" && (
                            <span className="text-[10px] text-muted-foreground block">
                              Eff: {effective}% (85% disc.)
                            </span>
                          )}
                        </div>
                      </div>

                      {/* Slider */}
                      <input
                        type="range"
                        min="0"
                        max="100"
                        value={currentLevel}
                        onChange={(e) =>
                          handleLevelChange(s.skill.slug, parseInt(e.target.value, 10), s.provenance)
                        }
                        className="w-full accent-primary h-1.5 bg-muted rounded-lg cursor-pointer"
                      />

                      <div className="flex items-center justify-between text-[11px] text-muted-foreground mt-2">
                        <span>Provenance: <strong className="text-foreground capitalize">{s.provenance}</strong></span>
                        <span>0% = None &bull; 100% = Expert</span>
                      </div>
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
            <div className="mt-6 pt-5 border-t border-border flex flex-col sm:flex-row gap-3 items-end">
              <div className="flex-1 w-full">
                <label className="text-xs font-semibold text-foreground block mb-1">
                  Add from Reference Catalog
                </label>
                <select
                  value={newSkillSlug}
                  onChange={(e) => setNewSkillSlug(e.target.value)}
                  className="w-full bg-background border border-border rounded-lg px-3 py-2 text-xs text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                >
                  <option value="">Select a skill to add...</option>
                  {refSkills
                    ?.filter((r) => !mySkills?.some((m) => m.skill.slug === r.slug))
                    .map((r) => (
                      <option key={r.slug} value={r.slug}>
                        {r.name} ({r.category})
                      </option>
                    ))}
                </select>
              </div>
              <button
                type="button"
                onClick={handleSaveAllSkills}
                disabled={!newSkillSlug || updateSkillsMutation.isPending}
                className="w-full sm:w-auto px-4 py-2 bg-secondary text-secondary-foreground text-xs font-medium rounded-lg hover:bg-secondary/80 transition-colors disabled:opacity-50 flex items-center justify-center gap-1.5"
              >
                <Plus className="w-4 h-4" /> Add Skill
              </button>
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
                <span className="text-[11px] font-semibold tracking-wider text-muted-foreground uppercase">
                  Target Career Role
                </span>
                <div className="flex items-center gap-3 mt-1">
                  <select
                    value={selectedRoleSlug || gapAnalysis?.role?.slug || ""}
                    onChange={(e) => {
                      const slug = e.target.value;
                      setSelectedRoleSlug(slug);
                      setGoalMutation.mutate(slug);
                    }}
                    className="bg-background border border-border rounded-lg px-3 py-1.5 text-sm font-semibold text-foreground focus:ring-1 focus:ring-primary focus:outline-none"
                  >
                    <option value="">Select Target Role...</option>
                    {jobRoles?.map((r) => (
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
                      {gapAnalysis?.summary.critical || 0}
                    </span>{" "}
                    Critical gaps
                  </div>
                  <div>
                    <span className="text-amber-500 font-bold">
                      {gapAnalysis?.summary.high || 0}
                    </span>{" "}
                    High priority
                  </div>
                </div>
              </div>
            </div>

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
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${priorityColor}`}>
                              {g.priority}
                            </span>
                          </td>
                          <td className="py-3 px-4 font-mono font-medium text-foreground">
                            +{g.match_gain}%
                          </td>
                        </tr>
                      );
                    })
                  ) : (
                    <tr>
                      <td colSpan={6} className="py-8 text-center text-muted-foreground">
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
                <span className="text-4xl font-black text-foreground">
                  {readiness ? readiness.score : 50}
                </span>
                <span className="text-muted-foreground font-semibold">/100</span>
              </div>
              <p className="text-xs text-muted-foreground max-w-xl leading-relaxed">
                {readiness?.explanation}
              </p>
            </div>

            <div className="flex flex-col gap-2">
              <button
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
                        +{comp.weighted_contribution.toFixed(1)} pts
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
                  <span className="capitalize">{readiness.strongest.key.replace("_", " ")} ({readiness.strongest.score}%)</span>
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
                  <span className="capitalize">{readiness.weakest.key.replace("_", " ")} ({readiness.weakest.score}%)</span>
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
    </div>
  );
}
