"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { apiClient } from "@/lib/api";
import { CheckCircle2, AlertCircle } from "lucide-react";

function ResetPasswordContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialToken = searchParams.get("token") || "";

  const [token, setToken] = useState(initialToken);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setErrorMsg(null);

    if (newPassword !== confirmPassword) {
      setErrorMsg("Passwords do not match.");
      setIsLoading(false);
      return;
    }

    try {
      await apiClient("/api/v1/auth/password/reset/", {
        method: "POST",
        body: JSON.stringify({
          token: token.trim(),
          new_password: newPassword,
          new_password_confirm: confirmPassword,
        }),
      });
      setIsSuccess(true);
    } catch (err: any) {
      setErrorMsg(err?.error?.message || "Invalid, used, or expired token.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight">Set new password</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Enter the secret reset token and choose a strong password.
        </p>
      </div>

      {isSuccess ? (
        <div className="p-4 rounded-xl border border-green-200 dark:border-green-900 bg-green-50 dark:bg-green-950/40 text-center space-y-3">
          <CheckCircle2 className="w-8 h-8 text-green-600 dark:text-green-400 mx-auto" />
          <p className="text-sm font-medium text-green-800 dark:text-green-300">
            Password reset successfully.
          </p>
          <p className="text-xs text-muted-foreground">
            All other active sessions have been revoked for your security.
          </p>
          <Link href="/login">
            <Button size="sm" className="mt-2">
              Sign in with new password
            </Button>
          </Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {errorMsg && (
            <div
              role="alert"
              className="p-3.5 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg flex items-center gap-2"
            >
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <Input
            label="Reset Token"
            name="token"
            required
            placeholder="Paste token from reset email"
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />

          <Input
            label="New Password (min 8 characters)"
            type="password"
            name="newPassword"
            required
            autoComplete="new-password"
            placeholder="••••••••"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />

          <Input
            label="Confirm New Password"
            type="password"
            name="confirmPassword"
            required
            autoComplete="new-password"
            placeholder="••••••••"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
          />

          <Button type="submit" className="w-full mt-2" isLoading={isLoading}>
            Update Password
          </Button>
        </form>
      )}

      <div className="text-center text-xs text-muted-foreground pt-4 border-t border-border">
        <Link href="/login" className="hover:text-primary">
          Cancel and return to sign in
        </Link>
      </div>
    </div>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<div className="text-sm text-muted-foreground">Loading reset form...</div>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
