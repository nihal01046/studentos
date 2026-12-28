"use client";

import React, { useState, useEffect } from "react";
import {
  Github,
  Star,
  GitFork,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  FolderGit2,
  ExternalLink,
  Code2,
  Layers,
  Sparkles,
  BookmarkCheck,
  FileCode,
  Check,
  X,
  Flame,
  Unlink,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api";

interface ScoreBreakdown {
  readme_score: number;
  skill_alignment_score: number;
  engineering_rigour_score: number;
  matched_skills: string[];
}

interface Repository {
  id: string;
  name: string;
  full_name: string;
  html_url: string;
  description: string;
  language: string;
  stars_count: number;
  forks_count: number;
  has_readme: boolean;
  has_tests: boolean;
  commit_count: number;
  topics: string[];
  role_relevance_score: number;
  score_breakdown: ScoreBreakdown;
  is_featured: boolean;
}

interface GitHubProfile {
  id?: string;
  connected?: boolean;
  username: string;
  profile_url: string;
  avatar_url: string;
  public_repos_count: number;
  total_stars_count: number;
  top_languages: string[];
  overall_relevance_score: number;
  last_synced_at: string;
  repositories: Repository[];
}

interface ProjectRecommendation {
  title: string;
  tagline: string;
  target_gap: string;
  suggested_stack: string[];
  difficulty: string;
  key_deliverables: string[];
}

interface OAuthLinkedSummary {
  provider: string;
  username: string;
  avatar: string;
  public_repos: number;
  skills: string[];
}

interface OAuthConnectStatus {
  connected: boolean;
  profile: OAuthLinkedSummary | null;
}

function getApiErrorMessage(err: any, fallback: string): string {
  if (err?.error?.message) return err.error.message;
  if (err?.message) return err.message;
  return fallback;
}

export default function GitHubPortfolioPage() {
  const [profile, setProfile] = useState<GitHubProfile | null>(null);
  const [oauthLink, setOauthLink] = useState<OAuthLinkedSummary | null>(null);
  const [recommendations, setRecommendations] = useState<ProjectRecommendation[]>([]);
  const [targetRole, setTargetRole] = useState<string>("Target Role");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [removing, setRemoving] = useState(false);
  const [togglingRepoId, setTogglingRepoId] = useState<string | null>(null);
  const [avatarError, setAvatarError] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [usernameInput, setUsernameInput] = useState("");
  const [activeTab, setActiveTab] = useState<"repositories" | "recommendations">("repositories");
  const [selectedRepo, setSelectedRepo] = useState<Repository | null>(null);

  useEffect(() => {
    void loadInitial();
  }, []);

  const loadInitial = async () => {
    setLoading(true);
    setErrorMsg(null);
    const [profRes, recRes, oauthRes] = await Promise.allSettled([
      apiClient<GitHubProfile>("/api/v1/github/profile/"),
      apiClient<{ target_role?: string; recommendations?: ProjectRecommendation[] }>(
        "/api/v1/github/recommendations/"
      ),
      apiClient<OAuthConnectStatus>("/api/connect/github/"),
    ]);

    let hasSyncedUsername = false;
    if (profRes.status === "fulfilled") {
      const data = profRes.value;
      if (data && data.username) {
        hasSyncedUsername = true;
        setProfile(data);
        setUsernameInput(data.username);
        if (data.repositories?.length > 0) {
          setSelectedRepo((prev) => prev || data.repositories[0]);
        }
      } else {
        setProfile(null);
      }
    } else {
      setErrorMsg(getApiErrorMessage(profRes.reason, "Failed to load GitHub profile."));
    }

    if (oauthRes.status === "fulfilled" && oauthRes.value?.connected && oauthRes.value?.profile) {
      setOauthLink(oauthRes.value.profile);
      if (!hasSyncedUsername && oauthRes.value.profile.username) {
        setUsernameInput(oauthRes.value.profile.username);
      }
    } else {
      setOauthLink(null);
    }

    if (recRes.status === "fulfilled") {
      setTargetRole(recRes.value.target_role || "Target Role");
      setRecommendations(recRes.value.recommendations || []);
    }
    setLoading(false);
  };

  const handleRemoveAccount = async () => {
    if (!profile && !oauthLink) return;
    setRemoving(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const ops: Promise<unknown>[] = [];
      if (profile) {
        ops.push(apiClient("/api/v1/github/profile/", { method: "DELETE" }));
      }
      if (oauthLink) {
        ops.push(apiClient("/api/connect/github/", { method: "DELETE" }));
      }
      await Promise.all(ops);
      setProfile(null);
      setOauthLink(null);
      setSelectedRepo(null);
      setUsernameInput("");
      setStatusMsg("Removed connected GitHub account and cleared synced data.");
    } catch (err: any) {
      setErrorMsg(getApiErrorMessage(err, "Failed to remove connected GitHub account."));
    } finally {
      setRemoving(false);
    }
  };

  const handleSync = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const cleaned = usernameInput.trim();
    if (!cleaned) {
      setErrorMsg("Enter a valid GitHub username before syncing.");
      return;
    }

    setSyncing(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const synced = await apiClient<GitHubProfile>("/api/v1/github/sync/", {
        method: "POST",
        body: JSON.stringify({ username: cleaned }),
      });
      if (synced) {
        setAvatarError(false);
        setProfile(synced);
      }
      setSelectedRepo(synced?.repositories?.[0] || null);
      setStatusMsg(
        synced?.repositories?.length
          ? `Synced ${synced.repositories.length} public repositories for @${synced.username}.`
          : `Connected @${synced.username}, but no public non-fork repositories were returned.`
      );
    } catch (err: any) {
      setErrorMsg(
        getApiErrorMessage(
          err,
          "GitHub synchronization failed. Check the username or try again later."
        )
      );
    } finally {
      setSyncing(false);
    }
  };

  const toggleFeatured = async (repo: Repository) => {
    setTogglingRepoId(repo.id);
    setErrorMsg(null);
    try {
      const updated = await apiClient<{ id: string; is_featured: boolean }>(
        `/api/v1/github/repositories/${repo.id}/`,
        {
          method: "PATCH",
          body: JSON.stringify({ is_featured: !repo.is_featured }),
        }
      );
      if (updated) {
        setProfile((prev) => {
          if (!prev) return prev;
          const updatedRepos = prev.repositories.map((r) =>
            r.id === repo.id ? { ...r, is_featured: updated.is_featured } : r
          );
          return { ...prev, repositories: updatedRepos };
        });
        if (selectedRepo?.id === repo.id) {
          setSelectedRepo((prev) =>
            prev ? { ...prev, is_featured: updated.is_featured } : null
          );
        }
      }
    } catch (err: any) {
      setErrorMsg(getApiErrorMessage(err, "Failed to update repository featured status."));
    } finally {
      setTogglingRepoId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center" role="status" aria-live="polite">
        <RefreshCw className="h-8 w-8 animate-spin text-primary" />
        <span className="ml-2 text-sm text-muted-foreground">Loading GitHub portfolio...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Header Banner */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight">GitHub Portfolio &amp; Code Analysis</h1>
            <Badge variant="outline">Live API Sync</Badge>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Real public repository sync from GitHub REST API with deterministic role alignment scoring for {targetRole}.
          </p>
        </div>

        {/* Sync Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <form onSubmit={handleSync} className="flex items-center gap-2">
            <label htmlFor="github-username-input" className="sr-only">
              GitHub username
            </label>
            <input
              id="github-username-input"
              type="text"
              placeholder="GitHub username"
              value={usernameInput}
              onChange={(e) => setUsernameInput(e.target.value)}
              className="rounded-md border border-input bg-background px-3 py-1.5 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            />
            <Button type="submit" disabled={syncing || !usernameInput.trim()} size="sm" className="gap-1.5">
              <RefreshCw className={`h-4 w-4 ${syncing ? "animate-spin" : ""}`} />
              {syncing ? "Syncing..." : profile ? "Resync Repos" : "Connect GitHub"}
            </Button>
          </form>
          <a
            href="/settings#connected-accounts"
            className="text-xs font-medium text-primary hover:underline px-2 py-1 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            OAuth &amp; Privacy Settings
          </a>
        </div>
      </div>

      {errorMsg && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 dark:border-red-900 p-3.5 text-sm text-red-800 dark:text-red-300"
        >
          <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" />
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

      {/* Profile Overview Card (If Connected) */}
      {profile ? (
        <Card className="bg-gradient-to-r from-card to-blue-50/20 border-border">
          <CardContent className="pt-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="flex items-center gap-4">
                <div className="relative">
                  {!avatarError && (profile.avatar_url || profile.username) ? (
                    <img
                      src={profile.avatar_url || `https://avatars.githubusercontent.com/${profile.username}`}
                      alt={`GitHub avatar for ${profile.username}`}
                      onError={() => setAvatarError(true)}
                      className="h-16 w-16 rounded-full border-2 border-primary/20 object-cover"
                    />
                  ) : (
                    <div className="h-16 w-16 rounded-full border-2 border-primary/20 bg-muted flex items-center justify-center">
                      <Github className="h-7 w-7 text-foreground" />
                    </div>
                  )}
                  <div className="absolute -bottom-1 -right-1 rounded-full bg-emerald-500 p-1 text-white">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                  </div>
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-xl font-bold">@{profile.username}</h2>
                    <a
                      href={profile.profile_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-muted-foreground hover:text-foreground"
                    >
                      <ExternalLink className="h-4 w-4" />
                    </a>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Last synced: {profile.last_synced_at ? new Date(profile.last_synced_at).toLocaleString() : "Just now"}
                  </p>
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {profile.top_languages.map((lang) => (
                      <Badge key={lang} variant="secondary" className="text-xs">
                        {lang}
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>

              {/* Relevance Metrics & Actions */}
              <div className="flex flex-col sm:flex-row sm:items-center gap-4 border-t md:border-t-0 md:border-l pt-4 md:pt-0 md:pl-6">
                <div className="grid grid-cols-3 gap-4 text-center">
                  <div>
                    <div className="text-2xl font-black text-primary">
                      {profile.overall_relevance_score}%
                    </div>
                    <div className="text-xs text-muted-foreground font-medium">Role Relevance</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold">{profile.public_repos_count}</div>
                    <div className="text-xs text-muted-foreground">Repositories</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold flex items-center justify-center gap-1 text-amber-500">
                      <Star className="h-4 w-4 fill-amber-500" />
                      {profile.total_stars_count}
                    </div>
                    <div className="text-xs text-muted-foreground">Stars Earned</div>
                  </div>
                </div>
                <Button
                  type="button"
                  variant="danger"
                  size="sm"
                  onClick={handleRemoveAccount}
                  isLoading={removing}
                  aria-label="Remove connected GitHub account"
                  className="shrink-0"
                >
                  <Unlink className="h-3.5 w-3.5" />
                  Remove Account
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : oauthLink ? (
        <Card className="bg-gradient-to-r from-card to-blue-50/20 border-border">
          <CardContent className="pt-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="flex items-center gap-4">
                <img
                  src={oauthLink.avatar || `https://avatars.githubusercontent.com/${oauthLink.username}`}
                  alt={`GitHub avatar for ${oauthLink.username}`}
                  className="h-14 w-14 rounded-full border-2 border-primary/20 object-cover shrink-0"
                />
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-xl font-bold">@{oauthLink.username}</h2>
                    <Badge variant="outline" className="gap-1 text-xs">
                      <CheckCircle2 className="h-3 w-3 text-green-700 dark:text-green-400" />
                      OAuth Connected
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    {oauthLink.public_repos} public{" "}
                    {oauthLink.public_repos === 1 ? "repository" : "repositories"} · Click Resync Repos above or below to run full repository scoring.
                  </p>
                  {oauthLink.skills.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {oauthLink.skills.map((slug) => (
                        <Badge key={slug} variant="secondary" className="text-xs">
                          {slug}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <Button
                  type="button"
                  variant="primary"
                  size="sm"
                  onClick={() => void handleSync()}
                  disabled={syncing || removing}
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
                  {syncing ? "Syncing..." : "Sync Repos Now"}
                </Button>
                <Button
                  type="button"
                  variant="danger"
                  size="sm"
                  onClick={handleRemoveAccount}
                  isLoading={removing}
                  aria-label="Remove connected GitHub account"
                >
                  <Unlink className="h-3.5 w-3.5" />
                  Remove Account
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card className="border-dashed p-8 text-center">
          <FolderGit2 className="mx-auto h-12 w-12 text-muted-foreground/60" />
          <h3 className="mt-3 text-lg font-semibold">No GitHub Portfolio Connected</h3>
          <p className="text-sm text-muted-foreground max-w-md mx-auto mt-1">
            Connect your GitHub profile above to compute deterministic role relevance scores, showcase featured repositories, and close your readiness gap.
          </p>
        </Card>
      )}

      {/* Tabs Switcher */}
      <div className="flex gap-2 border-b border-border overflow-x-auto">
        <button
          onClick={() => setActiveTab("repositories")}
          className={`pb-2.5 px-3 text-sm font-semibold border-b-2 transition-colors whitespace-nowrap ${
            activeTab === "repositories"
              ? "border-primary text-primary"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <div className="flex items-center gap-2">
            <Code2 className="h-4 w-4" />
            Analyzed Repositories ({profile?.repositories?.length || 0})
          </div>
        </button>
        <button
          onClick={() => setActiveTab("recommendations")}
          className={`pb-2.5 px-3 text-sm font-semibold border-b-2 transition-colors whitespace-nowrap ${
            activeTab === "recommendations"
              ? "border-primary text-primary"
              : "border-transparent text-muted-foreground hover:text-foreground"
          }`}
        >
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4" />
            Gap-Closing Project Specs ({recommendations.length})
          </div>
        </button>
      </div>

      {/* Tab 1: Repositories List & Detailed Breakdown */}
      {activeTab === "repositories" && (
        <div className="grid gap-6 md:grid-cols-12">
          {/* Repositories List */}
          <div className="md:col-span-7 space-y-4">
            {profile?.repositories && profile.repositories.length > 0 ? (
              profile.repositories.map((repo) => (
                <Card
                  key={repo.id}
                  className={`cursor-pointer transition-all hover:border-blue-500/50 ${
                    selectedRepo?.id === repo.id ? "border-blue-600 bg-blue-50/10 shadow-sm" : ""
                  }`}
                  onClick={() => setSelectedRepo(repo)}
                >
                  <CardContent className="pt-4 pb-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="font-bold text-base hover:text-blue-600">
                            {repo.name}
                          </h4>
                          {repo.is_featured && (
                            <Badge className="bg-amber-500/10 text-amber-600 border-amber-500/20 text-xs gap-1">
                              <Star className="h-3 w-3 fill-amber-500" /> Featured
                            </Badge>
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground line-clamp-2 mt-1">
                          {repo.description || "No repository description provided."}
                        </p>
                      </div>

                      {/* Score Badge */}
                      <div className="text-right flex-shrink-0">
                        <div className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-bold bg-primary/10 text-primary border border-primary/20">
                          {repo.role_relevance_score}% Match
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 mt-3 pt-3 border-t text-xs text-muted-foreground">
                      <div className="flex items-center gap-3">
                        {repo.language && (
                          <span className="font-medium text-foreground">{repo.language}</span>
                        )}
                        <span className="flex items-center gap-1">
                          <Star className="h-3.5 w-3.5" /> {repo.stars_count}
                        </span>
                        <span className="flex items-center gap-1">
                          <GitFork className="h-3.5 w-3.5" /> {repo.forks_count}
                        </span>
                      </div>

                      <div className="flex items-center gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={togglingRepoId === repo.id}
                          className="h-7 text-xs gap-1"
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleFeatured(repo);
                          }}
                        >
                          <BookmarkCheck className={`h-3.5 w-3.5 ${repo.is_featured ? "text-amber-500" : ""}`} />
                          {repo.is_featured ? "Unfeature" : "Feature"}
                        </Button>
                        <a
                          href={repo.html_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 hover:text-foreground"
                          onClick={(e) => e.stopPropagation()}
                        >
                          View Code <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))
            ) : (
              <div className="text-center py-10 border border-dashed rounded-lg text-muted-foreground">
                Connect your username above to inspect your repositories.
              </div>
            )}
          </div>

          {/* Selected Repository Score Breakdown Inspector */}
          <div className="md:col-span-5">
            {selectedRepo ? (
              <Card className="sticky top-6">
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base font-bold flex items-center gap-2">
                      <Layers className="h-4 w-4 text-blue-600" />
                      Deterministic Score Rubric
                    </CardTitle>
                    <Badge variant="outline">{selectedRepo.role_relevance_score}/100</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Breakdown for {selectedRepo.name} against {targetRole} expectations.
                  </p>
                </CardHeader>
                <CardContent className="space-y-4 text-sm">
                  {/* Documentation */}
                  <div className="rounded-md border p-3">
                    <div className="flex items-center justify-between text-xs font-semibold mb-1">
                      <span>Documentation & Clarity</span>
                      <span className="text-blue-600 font-bold">
                        {selectedRepo.score_breakdown?.readme_score || 0} / 25 pts
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                      {selectedRepo.has_readme ? (
                        <Check className="h-3.5 w-3.5 text-emerald-600" />
                      ) : (
                        <X className="h-3.5 w-3.5 text-rose-500" />
                      )}
                      <span>{selectedRepo.has_readme ? "README.md present" : "Missing README.md"}</span>
                    </div>
                  </div>

                  {/* Skill Alignment */}
                  <div className="rounded-md border p-3">
                    <div className="flex items-center justify-between text-xs font-semibold mb-1">
                      <span>Target Role Skill Alignment</span>
                      <span className="text-blue-600 font-bold">
                        {selectedRepo.score_breakdown?.skill_alignment_score || 0} / 40 pts
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-1 mt-2">
                      {selectedRepo.score_breakdown?.matched_skills?.length > 0 ? (
                        selectedRepo.score_breakdown.matched_skills.map((skill) => (
                          <Badge key={skill} variant="secondary" className="text-xs bg-emerald-50 text-emerald-700 border-emerald-200">
                            ✓ {skill}
                          </Badge>
                        ))
                      ) : (
                        <span className="text-xs text-muted-foreground">No target role skills matched in topics or language.</span>
                      )}
                    </div>
                  </div>

                  {/* Engineering Rigour */}
                  <div className="rounded-md border p-3">
                    <div className="flex items-center justify-between text-xs font-semibold mb-1">
                      <span>Engineering Rigour & Signals</span>
                      <span className="text-blue-600 font-bold">
                        {selectedRepo.score_breakdown?.engineering_rigour_score || 0} / 35 pts
                      </span>
                    </div>
                    <div className="space-y-1 mt-2 text-xs text-muted-foreground">
                      <div className="flex items-center gap-1.5">
                        {selectedRepo.has_tests ? (
                          <Check className="h-3.5 w-3.5 text-emerald-600" />
                        ) : (
                          <X className="h-3.5 w-3.5 text-amber-500" />
                        )}
                        <span>{selectedRepo.has_tests ? "Automated test suite configured" : "No test suite detected"}</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <Check className="h-3.5 w-3.5 text-emerald-600" />
                        <span>{selectedRepo.commit_count} Git commits logged</span>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ) : (
              <Card className="p-6 text-center text-muted-foreground text-xs">
                Select a repository to inspect its deterministic rubric score.
              </Card>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Gap-Closing Project Recommendations */}
      {activeTab === "recommendations" && (
        <div className="space-y-4">
          <div className="rounded-lg bg-blue-50/50 border border-blue-200/50 p-4">
            <h4 className="text-sm font-bold text-blue-900 flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-blue-600" />
              Tailored Project Blueprints for {targetRole}
            </h4>
            <p className="text-xs text-blue-700/80 mt-1">
              These build recommendations are deterministically mapped to your unclosed skill gaps. Building and publishing any of these repositories will directly elevate your role match and GitHub readiness score.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {recommendations.map((rec, i) => (
              <Card key={i} className="flex flex-col justify-between">
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="outline" className="text-xs text-blue-600 border-blue-300">
                      Closes Gap: {rec.target_gap}
                    </Badge>
                    <Badge className="bg-purple-100 text-purple-700 border-purple-200 text-xs">
                      {rec.difficulty}
                    </Badge>
                  </div>
                  <CardTitle className="text-base font-bold mt-2">{rec.title}</CardTitle>
                  <p className="text-xs text-muted-foreground">{rec.tagline}</p>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div>
                    <div className="text-xs font-semibold text-muted-foreground mb-1.5">Recommended Tech Stack:</div>
                    <div className="flex flex-wrap gap-1">
                      {rec.suggested_stack.map((tech) => (
                        <Badge key={tech} variant="secondary" className="text-xs">
                          {tech}
                        </Badge>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="text-xs font-semibold text-muted-foreground mb-1.5">Key Engineering Deliverables:</div>
                    <ul className="space-y-1 text-xs text-muted-foreground">
                      {rec.key_deliverables.map((del, dIdx) => (
                        <li key={dIdx} className="flex items-start gap-1.5">
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600 flex-shrink-0 mt-0.5" />
                          <span>{del}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
