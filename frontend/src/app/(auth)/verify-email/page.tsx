"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { apiClient } from "@/lib/api";
import { CheckCircle2, AlertCircle } from "lucide-react";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [token, setToken] = useState(initialToken);
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [message, setMessage] = useState("");

  const handleVerify = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!token.trim()) return;

    setStatus("loading");
    try {
      await apiClient("/api/v1/auth/verify-email/", {
        method: "POST",
        body: JSON.stringify({ token: token.trim() }),
      });
      setStatus("success");
      setMessage("Your email address has been verified successfully.");
    } catch (err: any) {
      setStatus("error");
      setMessage(err?.error?.message || "Invalid or expired verification token.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight">Verify your email</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Enter the verification code or token sent to your email.
        </p>
      </div>

      {status === "success" ? (
        <div className="p-4 rounded-xl border border-green-200 dark:border-green-900 bg-green-50 dark:bg-green-950/40 text-center space-y-3">
          <CheckCircle2 className="w-8 h-8 text-green-600 dark:text-green-400 mx-auto" />
          <p className="text-sm font-medium text-green-800 dark:text-green-300">
            {message}
          </p>
          <Link href="/dashboard">
            <Button size="sm" className="mt-2">
              Continue to Dashboard
            </Button>
          </Link>
        </div>
      ) : (
        <form onSubmit={handleVerify} className="space-y-4">
          {status === "error" && (
            <div
              role="alert"
              className="p-3.5 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg flex items-center gap-2"
            >
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{message}</span>
            </div>
          )}

          <Input
            label="Verification Token"
            name="token"
            required
            placeholder="Paste raw token from email"
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />

          <Button
            type="submit"
            className="w-full mt-2"
            isLoading={status === "loading"}
          >
            Verify Email
          </Button>
        </form>
      )}

      <div className="text-center text-xs text-muted-foreground pt-4 border-t border-border">
        <Link href="/login" className="hover:text-primary">
          Back to sign in
        </Link>
      </div>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={<div className="text-sm text-muted-foreground">Loading verification form...</div>}>
      <VerifyEmailContent />
    </Suspense>
  );
}
