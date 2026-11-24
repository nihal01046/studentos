"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { apiClient } from "@/lib/api";
import { ApiError } from "@/lib/types";

export default function RegisterPage() {
  const router = useRouter();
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
      await apiClient("/api/v1/auth/register/", {
        method: "POST",
        body: JSON.stringify({
          email: formData.email,
          password: formData.password,
          password_confirm: formData.passwordConfirm,
          first_name: formData.firstName,
          last_name: formData.lastName,
        }),
      });
      // Redirect to login or onboarding
      router.push("/login?registered=true");
    } catch (err: any) {
      const apiErr = err as ApiError;
      if (apiErr?.error?.details) {
        const details = apiErr.error.details;
        const mapped: Record<string, string> = {};
        for (const [key, val] of Object.entries(details)) {
          mapped[key] = Array.isArray(val) ? String(val[0]) : String(val);
        }
        setFieldErrors(mapped);
      } else {
        setGeneralError(apiErr?.error?.message || "Registration failed.");
      }
    } finally {
      setIsLoading(false);
    }
  };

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
