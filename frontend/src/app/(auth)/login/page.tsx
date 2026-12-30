"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Mail } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { apiClient } from "@/lib/api";
import { queryClient } from "@/lib/query";
import { ApiError } from "@/lib/types";

const UNVERIFIED_EMAIL_MESSAGE = "Please verify your email before signing in.";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [needsVerification, setNeedsVerification] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [resendSuccess, setResendSuccess] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setErrorMsg(null);
    setNeedsVerification(false);
    setResendSuccess(null);
    setResendError(null);

    try {
      await apiClient("/api/v1/auth/login/", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      // Invalidate queries and navigate to dashboard
      await queryClient.invalidateQueries({ queryKey: ["auth", "me"] });
      router.push("/dashboard");
    } catch (err: any) {
      const apiErr = err as ApiError;
      const message =
        apiErr?.error?.message || "Invalid email or password. Please try again.";
      setErrorMsg(message);
      setNeedsVerification(message === UNVERIFIED_EMAIL_MESSAGE);
    } finally {
      setIsLoading(false);
    }
  };

  const handleResendVerification = async () => {
    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setResendError("Please enter your email address first.");
      return;
    }

    setIsResending(true);
    setResendSuccess(null);
    setResendError(null);

    try {
      await apiClient("/api/v1/auth/resend-verification/", {
        method: "POST",
        body: JSON.stringify({ email: trimmedEmail }),
      });
      setResendSuccess(
        `Verification link sent to ${trimmedEmail} if the account is unverified. Check your inbox before signing in.`
      );
    } catch (err: any) {
      const apiErr = err as ApiError;
      setResendError(
        apiErr?.error?.message || "Unable to resend verification email right now."
      );
    } finally {
      setIsResending(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight">Sign in to GO StudentOS</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Continue building your career roadmap.
        </p>
      </div>

      {errorMsg && (
        <div
          role="alert"
          className="p-3.5 text-xs text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg space-y-2.5"
        >
          <div className="flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{errorMsg}</span>
          </div>

          {needsVerification && (
            <div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleResendVerification}
                isLoading={isResending}
                className="bg-card"
              >
                <Mail className="w-3.5 h-3.5" />
                Resend verification email
              </Button>
            </div>
          )}
        </div>
      )}

      {resendSuccess && (
        <div
          role="status"
          className="p-3.5 text-xs text-green-800 dark:text-green-300 bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-900 rounded-lg flex items-start gap-2"
        >
          <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{resendSuccess}</span>
        </div>
      )}

      {resendError && (
        <div
          role="alert"
          className="p-3.5 text-xs text-red-700 dark:text-red-300 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg flex items-start gap-2"
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{resendError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <Input
          label="College Email"
          type="email"
          name="email"
          autoComplete="email"
          required
          placeholder="your.name@college.edu"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />

        <div className="space-y-1">
          <Input
            label="Password"
            type="password"
            name="password"
            autoComplete="current-password"
            required
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <div className="flex justify-end pt-1">
            <Link
              href="/forgot-password"
              className="text-xs text-muted-foreground hover:text-primary transition-colors"
            >
              Forgot password?
            </Link>
          </div>
        </div>

        <Button type="submit" className="w-full mt-2" isLoading={isLoading}>
          Sign in
        </Button>
      </form>

      <div className="text-center text-xs text-muted-foreground pt-4 border-t border-border">
        Don&apos;t have an account?{" "}
        <Link href="/register" className="font-semibold text-primary hover:underline">
          Create an account
        </Link>
      </div>
    </div>
  );
}
