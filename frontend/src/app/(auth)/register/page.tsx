"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Mail } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { apiClient } from "@/lib/api";
import { ApiError } from "@/lib/types";

interface RegisterResponseData {
  user: {
    email: string;
  };
  email_sent?: boolean;
}

export default function RegisterPage() {
  const [formData, setFormData] = useState({
    firstName: "",
    lastName: "",
    email: "",
    password: "",
    passwordConfirm: "",
  });
  const [isLoading, setIsLoading] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [generalError, setGeneralError] = useState<string | null>(null);
  const [registeredInfo, setRegisteredInfo] = useState<{
    email: string;
    emailSent: boolean;
  } | null>(null);
  const [isResending, setIsResending] = useState(false);
  const [resendSuccess, setResendSuccess] = useState<string | null>(null);
  const [resendError, setResendError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setFieldErrors({});
    setGeneralError(null);

    if (formData.password !== formData.passwordConfirm) {
      setFieldErrors({ passwordConfirm: "Passwords do not match." });
      setIsLoading(false);
      return;
    }

    try {
      const res = await apiClient<RegisterResponseData>("/api/v1/auth/register/", {
        method: "POST",
        body: JSON.stringify({
          email: formData.email,
          password: formData.password,
          password_confirm: formData.passwordConfirm,
          first_name: formData.firstName,
          last_name: formData.lastName,
        }),
      });
      setRegisteredInfo({
        email: res?.user?.email || formData.email.trim().toLowerCase(),
        emailSent: res?.email_sent !== false,
      });
    } catch (err: any) {
      const apiErr = err as ApiError;
      const details = apiErr?.error?.details;
      const knownFields = new Set([
        "first_name",
        "last_name",
        "email",
        "password",
        "password_confirm",
        "passwordConfirm",
      ]);

      if (details && Object.keys(details).length > 0) {
        const mapped: Record<string, string> = {};
        const unmappedMessages: string[] = [];

        for (const [key, val] of Object.entries(details)) {
          const msg = Array.isArray(val) ? val.map(String).join(" ") : String(val);
          if (!msg) continue;
          if (knownFields.has(key)) {
            mapped[key === "password_confirm" ? "passwordConfirm" : key] = msg;
          } else {
            unmappedMessages.push(msg);
          }
        }

        setFieldErrors(mapped);
        if (unmappedMessages.length > 0) {
          setGeneralError(unmappedMessages.join(" "));
        } else if (Object.keys(mapped).length === 0) {
          setGeneralError(apiErr?.error?.message || "Registration failed.");
        }
      } else {
        setGeneralError(apiErr?.error?.message || "Registration failed.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleResend = async () => {
    if (!registeredInfo) return;
    setIsResending(true);
    setResendSuccess(null);
    setResendError(null);
    try {
      await apiClient("/api/v1/auth/resend-verification/", {
        method: "POST",
        body: JSON.stringify({ email: registeredInfo.email }),
      });
      setResendSuccess(
        `Verification link sent to ${registeredInfo.email}. Open the link in your inbox before signing in.`
      );
    } catch (err: any) {
      const apiErr = err as ApiError;
      setResendError(
        apiErr?.error?.message || "Unable to send verification email right now."
      );
    } finally {
      setIsResending(false);
    }
  };

  if (registeredInfo) {
    return (
      <div className="space-y-6">
        <div className="space-y-2">
          <div className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-primary/10 text-primary">
            <Mail className="w-5 h-5" />
          </div>
          <h2 className="text-xl font-bold tracking-tight">Verify your email before signing in</h2>
        </div>

        {registeredInfo.emailSent ? (
          <div
            role="status"
            className="p-4 rounded-xl border border-green-200 dark:border-green-900 bg-green-50 dark:bg-green-950/40 text-xs sm:text-sm text-green-900 dark:text-green-200 space-y-2"
          >
            <div className="flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-green-700 dark:text-green-400" />
              <p>
                We sent a verification link to{" "}
                <strong className="font-semibold break-all">{registeredInfo.email}</strong>. You must
                verify your email address before signing in.
              </p>
            </div>
          </div>
        ) : (
          <div
            role="alert"
            className="p-4 rounded-xl border border-amber-200 dark:border-amber-900 bg-amber-50 dark:bg-amber-950/40 text-xs sm:text-sm text-amber-900 dark:text-amber-200 space-y-2"
          >
            <div className="flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700 dark:text-amber-400" />
              <p>
                Your account for{" "}
                <strong className="font-semibold break-all">{registeredInfo.email}</strong> was
                created, but we could not send the verification email right now. Please request a
                verification email again and verify before signing in.
              </p>
            </div>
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

        <div className="flex flex-col sm:flex-row gap-3">
          <Button
            type="button"
            variant="outline"
            onClick={handleResend}
            isLoading={isResending}
            className="w-full"
          >
            <Mail className="w-4 h-4" />
            Resend verification email
          </Button>
          <Link href="/login" className="w-full">
            <Button type="button" className="w-full">
              Go to Sign in
            </Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight">Create your account</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Start building your verified career readiness score.
        </p>
      </div>

      {generalError && (
        <div
          role="alert"
          className="p-3.5 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg"
        >
          {generalError}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <Input
            label="First Name"
            name="firstName"
            required
            placeholder="Aarav"
            value={formData.firstName}
            onChange={(e) => setFormData({ ...formData, firstName: e.target.value })}
            error={fieldErrors["first_name"]}
          />
          <Input
            label="Last Name"
            name="lastName"
            placeholder="Nair"
            value={formData.lastName}
            onChange={(e) => setFormData({ ...formData, lastName: e.target.value })}
            error={fieldErrors["last_name"]}
          />
        </div>

        <Input
          label="College Email"
          type="email"
          name="email"
          required
          autoComplete="email"
          placeholder="your.name@college.edu"
          value={formData.email}
          onChange={(e) => setFormData({ ...formData, email: e.target.value })}
          error={fieldErrors["email"]}
        />

        <Input
          label="Password (min 8 characters)"
          type="password"
          name="password"
          required
          autoComplete="new-password"
          placeholder="••••••••"
          helperText="At least 8 characters with letters and numbers (avoid common passwords like 12345678)."
          value={formData.password}
          onChange={(e) => setFormData({ ...formData, password: e.target.value })}
          error={fieldErrors["password"]}
        />

        <Input
          label="Confirm Password"
          type="password"
          name="passwordConfirm"
          required
          autoComplete="new-password"
          placeholder="••••••••"
          value={formData.passwordConfirm}
          onChange={(e) => setFormData({ ...formData, passwordConfirm: e.target.value })}
          error={fieldErrors["passwordConfirm"]}
        />

        <Button type="submit" className="w-full mt-2" isLoading={isLoading}>
          Create account
        </Button>
      </form>

      <div className="text-center text-xs text-muted-foreground pt-4 border-t border-border">
        Already have an account?{" "}
        <Link href="/login" className="font-semibold text-primary hover:underline">
          Sign in
        </Link>
      </div>
    </div>
  );
}
