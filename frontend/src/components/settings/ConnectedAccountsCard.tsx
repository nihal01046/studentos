"use client";

import React, { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/badge";
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  FolderGit2,
  Github,
  Info,
  Link2,
  ShieldCheck,
  Trash2,
  Unlink,
  X,
} from "lucide-react";

interface LinkedAccount {
  provider: string;
  username: string;
  avatar: string;
  public_repos: number;
  skills: string[];
  updated_at: string | null;
}

interface ConsentHistoryItem {
  provider: string;
  notice_version: string;
  given_at: string | null;
  withdrawn_at: string | null;
}

interface ProviderMeta {
  label: string;
  configured: boolean;
  callback_url?: string;
  notice_version: string;
}

interface ConnectOverview {
  links: LinkedAccount[];
  providers: Record<string, ProviderMeta>;
  consents: ConsentHistoryItem[];
}

interface StartNoticeResponse {
  provider: string;
  label: string;
  notice: string;
  notice_details: {
    who_we_are: string;
    what_we_collect: string;
    why: string;
    sharing: string;
    how_long: string;
    your_choices: string;
    age: string;
  };
  version: string;
  configured: boolean;
  callback_url?: string;
}

function getApiErrorMessage(err: any, fallback: string): string {
  if (err?.error?.message) return err.error.message;
  if (err?.message) return err.message;
  return fallback;
}

export function ConnectedAccountsCard() {
  const [overview, setOverview] = useState<ConnectOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  // Privacy Notice Modal state
  const [showConsentModal, setShowConsentModal] = useState(false);
  const [noticeLoading, setNoticeLoading] = useState(false);
  const [noticeData, setNoticeData] = useState<StartNoticeResponse | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);
  const [agreed, setAgreed] = useState(false);
  const [isAdult, setIsAdult] = useState(false);
  const [startingOAuth, setStartingOAuth] = useState(false);

  const loadOverview = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await apiClient<ConnectOverview>("/api/connect/");
      setOverview(data);
    } catch (err: any) {
      setErrorMsg(getApiErrorMessage(err, "Unable to load connected accounts."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadOverview();
  }, []);

  useEffect(() => {
    if (!showConsentModal) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setShowConsentModal(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [showConsentModal]);

  const openGitHubConnectModal = async () => {
    setShowConsentModal(true);
    setNoticeLoading(true);
    setModalError(null);
    setAgreed(false);
    setIsAdult(false);
    try {
      const data = await apiClient<StartNoticeResponse>("/api/connect/github/start/");
      setNoticeData(data);
    } catch (err: any) {
      setModalError(getApiErrorMessage(err, "Could not load privacy notice."));
    } finally {
      setNoticeLoading(false);
    }
  };

  const handleStartOAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noticeData) return;
    setStartingOAuth(true);
    setModalError(null);
    try {
      const res = await apiClient<{ url: string }>("/api/connect/github/start/", {
        method: "POST",
        body: JSON.stringify({
          agreed,
          is_adult: isAdult,
          version: noticeData.version,
        }),
      });
      if (res?.url) {
        window.location.assign(res.url);
      }
    } catch (err: any) {
      setModalError(getApiErrorMessage(err, "Unable to start GitHub authorization."));
    } finally {
      setStartingOAuth(false);
    }
  };

  const handleDisconnectProvider = async (provider: string) => {
    setActionLoading(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      await apiClient(`/api/connect/${provider}/`, { method: "DELETE" });
      setStatusMsg("GitHub account disconnected and consent withdrawn.");
      await loadOverview();
    } catch (err: any) {
      setErrorMsg(getApiErrorMessage(err, "Failed to disconnect account."));
    } finally {
      setActionLoading(false);
    }
  };

  const handleDeleteAllConnected = async () => {
    setActionLoading(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      await apiClient("/api/connect/", { method: "DELETE" });
      setStatusMsg("All connected account data deleted and active consents withdrawn.");
      await loadOverview();
    } catch (err: any) {
      setErrorMsg(getApiErrorMessage(err, "Failed to delete connected data."));
    } finally {
      setActionLoading(false);
    }
  };

  const githubLink = overview?.links.find((l) => l.provider === "github");
  const githubMeta = overview?.providers?.github;
  const activeConsentsCount =
    overview?.consents?.filter((c) => !c.withdrawn_at).length ?? 0;

  return (
    <>
      <Card
        title="Connected Accounts & Privacy"
        subtitle="Link GitHub via OAuth to verify repository languages for your skills and career roadmap"
      >
        <div id="connected-accounts" className="space-y-4">
          {errorMsg && (
            <div
              role="alert"
              className="flex items-start gap-2.5 p-3 rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-400 text-sm"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}

          {statusMsg && (
            <div
              role="status"
              className="flex items-start gap-2.5 p-3 rounded-lg bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-900 text-green-800 dark:text-green-400 text-sm"
            >
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{statusMsg}</span>
            </div>
          )}

          {loading ? (
            <p className="text-sm text-muted-foreground">Loading connected accounts...</p>
          ) : (
            <div className="rounded-lg border border-border p-4 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-start gap-3">
                  {githubLink?.avatar ? (
                    <img
                      src={githubLink.avatar}
                      alt={`GitHub avatar for ${githubLink.username}`}
                      className="w-10 h-10 rounded-full border border-border shrink-0 object-cover"
                    />
                  ) : (
                    <div className="w-10 h-10 rounded-full bg-muted flex items-center justify-center shrink-0">
                      <Github className="w-5 h-5 text-foreground" />
                    </div>
                  )}

                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="text-sm font-semibold text-foreground">GitHub</h4>
                      {githubLink ? (
                        <Badge variant="outline" className="gap-1 text-xs">
                          <CheckCircle2 className="w-3.5 h-3.5 text-green-700 dark:text-green-400" />
                          <span>Connected as @{githubLink.username}</span>
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="gap-1 text-xs text-muted-foreground">
                          <Link2 className="w-3.5 h-3.5" />
                          <span>Not connected</span>
                        </Badge>
                      )}
                      {githubMeta && !githubMeta.configured && (
                        <Badge variant="outline" className="gap-1 text-xs text-amber-800 dark:text-amber-300 border-amber-300 dark:border-amber-800">
                          <Info className="w-3.5 h-3.5" />
                          <span>Server OAuth unconfigured</span>
                        </Badge>
                      )}
                    </div>

                    {githubLink ? (
                      <div className="mt-1.5 space-y-1.5 text-xs text-muted-foreground">
                        <p className="flex items-center gap-1.5">
                          <FolderGit2 className="w-3.5 h-3.5 shrink-0" />
                          <span>
                            {githubLink.public_repos} public{" "}
                            {githubLink.public_repos === 1 ? "repository" : "repositories"}
                          </span>
                        </p>
                        {githubLink.skills.length > 0 ? (
                          <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                            <span className="text-foreground font-medium">Detected skills:</span>
                            {githubLink.skills.map((slug) => (
                              <Badge key={slug} variant="secondary" className="text-[11px]">
                                {slug}
                              </Badge>
                            ))}
                          </div>
                        ) : (
                          <p>No matching public repository languages detected.</p>
                        )}
                      </div>
                    ) : (
                      <p className="text-xs text-muted-foreground mt-1">
                        Read-only public access to collect your username, avatar, public repo count, and repository languages. Requires notice agreement & age 18+.
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  <Button
                    type="button"
                    size="sm"
                    variant={githubLink ? "outline" : "primary"}
                    onClick={openGitHubConnectModal}
                    disabled={actionLoading}
                  >
                    <Github className="w-3.5 h-3.5" />
                    {githubLink ? "Reconnect / Review Notice" : "Connect GitHub..."}
                  </Button>

                  {githubLink && (
                    <Button
                      type="button"
                      size="sm"
                      variant="danger"
                      onClick={() => handleDisconnectProvider("github")}
                      disabled={actionLoading}
                    >
                      <Unlink className="w-3.5 h-3.5" />
                      Disconnect
                    </Button>
                  )}
                </div>
              </div>

              {(githubLink || activeConsentsCount > 0) && (
                <div className="pt-3 border-t border-border flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                    <ShieldCheck className="w-4 h-4 text-primary shrink-0" />
                    <span>
                      You can delete all linked profile data and withdraw active consent at any time.
                    </span>
                  </p>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={handleDeleteAllConnected}
                    disabled={actionLoading}
                    className="text-red-700 dark:text-red-400 border-red-300 dark:border-red-900 hover:bg-red-50 dark:hover:bg-red-950/30"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    Delete All Connected Data
                  </Button>
                </div>
              )}
            </div>
          )}

          {overview?.consents && overview.consents.length > 0 && (
            <div className="text-xs text-muted-foreground space-y-1.5">
              <p className="font-medium text-foreground">Consent Audit Trail</p>
              <ul className="space-y-1">
                {overview.consents.slice(0, 3).map((item, idx) => (
                  <li
                    key={`${item.provider}-${item.given_at || idx}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-md bg-muted/50 px-3 py-1.5"
                  >
                    <span className="capitalize font-medium text-foreground">
                      {item.provider} (Notice v{item.notice_version})
                    </span>
                    <span>
                      Agreed:{" "}
                      {item.given_at ? new Date(item.given_at).toLocaleString() : "Recorded"}
                      {item.withdrawn_at
                        ? ` · Withdrawn: ${new Date(item.withdrawn_at).toLocaleString()}`
                        : " · Active"}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </Card>

      {showConsentModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="github-consent-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
          onClick={(e) => {
            if (e.target === e.currentTarget) setShowConsentModal(false);
          }}
        >
          <div className="bg-card text-card-foreground rounded-xl border border-border max-w-lg w-full max-h-[90vh] overflow-y-auto p-6 shadow-xl space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-lg bg-primary/10 text-primary flex items-center justify-center shrink-0">
                  <ShieldCheck className="w-5 h-5" />
                </div>
                <div>
                  <h3 id="github-consent-title" className="font-bold text-base">
                    Privacy Notice: Connect GitHub
                  </h3>
                  {noticeData && (
                    <p className="text-xs text-muted-foreground">
                      Notice version {noticeData.version} · DPDP consent required
                    </p>
                  )}
                </div>
              </div>
              <button
                type="button"
                onClick={() => setShowConsentModal(false)}
                className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                aria-label="Close privacy notice dialog"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {noticeLoading ? (
              <p className="text-sm text-muted-foreground py-4">Loading privacy notice...</p>
            ) : noticeData ? (
              <form onSubmit={handleStartOAuth} className="space-y-4">
                <div className="rounded-lg bg-muted/60 border border-border p-3.5 text-xs space-y-2 leading-relaxed">
                  <p className="text-sm text-foreground font-medium">{noticeData.notice}</p>
                  <dl className="space-y-1.5 pt-1 border-t border-border/70">
                    <div>
                      <dt className="font-semibold text-foreground inline">Who we are: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.who_we_are}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-foreground inline">What we collect: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.what_we_collect}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-foreground inline">Why: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.why}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-foreground inline">Sharing: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.sharing}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-foreground inline">How long: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.how_long}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-foreground inline">Your choices: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.your_choices}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-foreground inline">Age: </dt>
                      <dd className="inline text-muted-foreground">
                        {noticeData.notice_details.age}
                      </dd>
                    </div>
                  </dl>
                </div>

                {!noticeData.configured && (
                  <div
                    role="status"
                    className="flex items-start gap-2.5 p-3 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 text-amber-900 dark:text-amber-300 text-xs"
                  >
                    <Info className="w-4 h-4 shrink-0 mt-0.5" />
                    <div className="space-y-1">
                      <p>
                        GitHub OAuth client credentials (<code>GITHUB_CLIENT_ID</code> and{" "}
                        <code>GITHUB_CLIENT_SECRET</code>) are not configured on this server yet.
                      </p>
                      <p>
                        Configure them in <code>backend/.env</code> with GitHub Authorization callback URL:{" "}
                        <code className="break-all">
                          {noticeData.callback_url || "http://localhost:3000/connect/github"}
                        </code>
                      </p>
                    </div>
                  </div>
                )}

                {modalError && (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 p-3 rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-400 text-xs"
                  >
                    <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                    <span>{modalError}</span>
                  </div>
                )}

                <div className="space-y-3">
                  <label className="flex items-start gap-2.5 cursor-pointer text-sm">
                    <input
                      type="checkbox"
                      checked={agreed}
                      onChange={(e) => setAgreed(e.target.checked)}
                      className="mt-1 h-4 w-4 rounded border-input text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                    />
                    <span>
                      I agree to the collection and use of my GitHub profile data as described in Notice v{noticeData.version}.
                    </span>
                  </label>

                  <label className="flex items-start gap-2.5 cursor-pointer text-sm">
                    <input
                      type="checkbox"
                      checked={isAdult}
                      onChange={(e) => setIsAdult(e.target.checked)}
                      className="mt-1 h-4 w-4 rounded border-input text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                    />
                    <span>I confirm that I am aged 18 or over.</span>
                  </label>
                </div>

                <div className="flex items-center justify-end gap-2 pt-2">
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setShowConsentModal(false)}
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    variant="primary"
                    size="sm"
                    isLoading={startingOAuth}
                    disabled={!agreed || !isAdult || !noticeData.configured}
                  >
                    Continue to GitHub
                    <ExternalLink className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </form>
            ) : (
              <div className="space-y-3">
                {modalError && (
                  <div
                    role="alert"
                    className="flex items-start gap-2.5 p-3 rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-400 text-xs"
                  >
                    <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                    <span>{modalError}</span>
                  </div>
                )}
                <div className="flex justify-end">
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setShowConsentModal(false)}
                  >
                    Close
                  </Button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}
