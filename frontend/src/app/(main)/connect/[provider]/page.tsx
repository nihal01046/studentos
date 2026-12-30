"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { apiClient } from "@/lib/api";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/badge";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  FolderGit2,
  Github,
  Linkedin,
  Loader2,
  Mail,
} from "lucide-react";

interface ConnectedProfileData {
  username?: string;
  name?: string;
  email?: string;
  sub?: string;
  avatar: string;
  public_repos?: number;
  skills?: string[];
}

function getApiErrorMessage(err: any, fallback: string): string {
  if (err?.error?.message) return err.error.message;
  if (err?.message) return err.message;
  return fallback;
}

function ConnectCallbackInner() {
  const params = useParams<{ provider?: string }>();
  const searchParams = useSearchParams();
  const provider = String(params?.provider || "").toLowerCase();
  const providerLabel = provider === "linkedin" ? "LinkedIn" : provider === "github" ? "GitHub" : provider;

  const code = searchParams.get("code") || "";
  const state = searchParams.get("state") || "";
  const oauthError = searchParams.get("error") || "";
  const oauthErrorDescription = searchParams.get("error_description") || "";

  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [linked, setLinked] = useState<ConnectedProfileData | null>(null);
  const submittedRef = useRef(false);

  useEffect(() => {
    if (submittedRef.current) return;
    submittedRef.current = true;

    const completeLink = async () => {
      if (!provider) {
        setErrorMsg("Missing OAuth provider in callback URL.");
        setLoading(false);
        return;
      }
      if (oauthError) {
        setErrorMsg(
          oauthErrorDescription || `Authorization was cancelled or denied (${oauthError}).`
        );
        setLoading(false);
        return;
      }
      if (!code || !state) {
        setErrorMsg("Missing authorization code or state parameter from provider.");
        setLoading(false);
        return;
      }

      try {
        const res = await apiClient<ConnectedProfileData>(`/api/connect/${provider}/`, {
          method: "POST",
          body: JSON.stringify({ code, state }),
        });
        setLinked(res);
      } catch (err: any) {
        setErrorMsg(
          getApiErrorMessage(
            err,
            "Unable to verify and link your external account. Ensure consent was recorded in Settings."
          )
        );
      } finally {
        setLoading(false);
      }
    };

    void completeLink();
  }, [provider, code, state, oauthError, oauthErrorDescription]);

  const isLinkedIn = provider === "linkedin";

  return (
    <div className="max-w-xl mx-auto py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          {providerLabel || "Account"} Connection
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Completing OAuth verification and updating your linked GO StudentOS profile.
        </p>
      </div>

      <Card>
        {loading ? (
          <div
            className="flex items-center gap-3 py-6 text-sm text-muted-foreground"
            role="status"
            aria-live="polite"
          >
            <Loader2 className="w-5 h-5 animate-spin text-primary shrink-0" />
            <span>Exchanging one-time authorization code with {providerLabel}...</span>
          </div>
        ) : errorMsg ? (
          <div className="space-y-4">
            <div
              role="alert"
              className="flex items-start gap-2.5 p-3.5 rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-400 text-sm"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link href="/settings">
                <Button variant="primary" size="sm">
                  <ArrowLeft className="w-3.5 h-3.5" />
                  Back to Settings
                </Button>
              </Link>
              <Link href="/github">
                <Button variant="outline" size="sm">
                  Go to GitHub Portfolio
                </Button>
              </Link>
            </div>
          </div>
        ) : linked ? (
          <div className="space-y-5">
            <div
              role="status"
              className="flex items-start gap-2.5 p-3.5 rounded-lg bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-900 text-green-800 dark:text-green-400 text-sm"
            >
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>
                Connected {providerLabel} account{" "}
                <strong>
                  {isLinkedIn ? linked.name || linked.email || "verified" : `@${linked.username}`}
                </strong>{" "}
                successfully.
              </span>
            </div>

            <div className="flex items-center gap-4 p-4 rounded-lg border border-border">
              {linked.avatar ? (
                <img
                  src={linked.avatar}
                  alt={`${providerLabel} profile avatar`}
                  className="w-12 h-12 rounded-full border border-border object-cover shrink-0"
                />
              ) : (
                <div className="w-12 h-12 rounded-full bg-muted flex items-center justify-center shrink-0">
                  {isLinkedIn ? <Linkedin className="w-6 h-6" /> : <Github className="w-6 h-6" />}
                </div>
              )}
              <div className="space-y-1">
                <p className="font-semibold text-foreground">
                  {isLinkedIn ? linked.name || "LinkedIn Profile" : `@${linked.username}`}
                </p>
                {isLinkedIn ? (
                  linked.email && (
                    <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                      <Mail className="w-3.5 h-3.5" />
                      <span>{linked.email}</span>
                    </p>
                  )
                ) : (
                  <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                    <FolderGit2 className="w-3.5 h-3.5" />
                    <span>{linked.public_repos ?? 0} public repositories</span>
                  </p>
                )}
              </div>
            </div>

            {!isLinkedIn && (
              <div className="space-y-2">
                <p className="text-xs font-medium text-foreground">
                  Detected languages mapped to Career Roadmap skills:
                </p>
                {linked.skills && linked.skills.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {linked.skills.map((slug) => (
                      <Badge key={slug} variant="secondary">
                        {slug}
                      </Badge>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    No matching public repository languages found yet.
                  </p>
                )}
              </div>
            )}

            <div className="flex flex-wrap gap-2 pt-2">
              <Link href="/skills">
                <Button variant="primary" size="sm">
                  View Skills &amp; Gaps
                </Button>
              </Link>
              <Link href="/roadmap">
                <Button variant="outline" size="sm">
                  Open Career Roadmap
                </Button>
              </Link>
              <Link href="/settings">
                <Button variant="secondary" size="sm">
                  Manage in Settings
                </Button>
              </Link>
            </div>
          </div>
        ) : null}
      </Card>
    </div>
  );
}

export default function ConnectProviderCallbackPage() {
  return (
    <Suspense
      fallback={
        <div
          className="max-w-xl mx-auto py-8 flex items-center gap-2 text-sm text-muted-foreground"
          role="status"
        >
          <Loader2 className="w-4 h-4 animate-spin text-primary" />
          <span>Loading connection status...</span>
        </div>
      }
    >
      <ConnectCallbackInner />
    </Suspense>
  );
}
