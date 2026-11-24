"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { apiClient } from "@/lib/api";
import { MailCheck } from "lucide-react";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      // Endpoint always returns 202 regardless of whether account exists
      await apiClient("/api/v1/auth/password/forgot/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setIsSubmitted(true);
    } catch {
      // Anti-enumeration: still display submitted state
      setIsSubmitted(true);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold tracking-tight">Reset password</h2>
        <p className="text-sm text-muted-foreground mt-1">
          Enter your registered college email to receive a password reset token.
        </p>
      </div>

      {isSubmitted ? (
        <div className="p-4 rounded-xl border border-border bg-muted/40 text-center space-y-3">
          <MailCheck className="w-8 h-8 text-primary mx-auto" />
          <p className="text-sm font-medium text-foreground">
            Check your inbox
          </p>
          <p className="text-xs text-muted-foreground">
            If an account is associated with {email}, a password reset link has been dispatched. Single-use tokens expire in 1 hour.
          </p>
          <div className="pt-2">
            <Link href="/reset-password">
              <Button size="sm" variant="outline">
                Enter Reset Token
              </Button>
            </Link>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="College Email"
            type="email"
            name="email"
            required
            placeholder="your.name@college.edu"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />

          <Button type="submit" className="w-full mt-2" isLoading={isLoading}>
            Send reset instructions
          </Button>
        </form>
      )}

      <div className="text-center text-xs text-muted-foreground pt-4 border-t border-border">
        Remember your password?{" "}
        <Link href="/login" className="font-semibold text-primary hover:underline">
          Sign in
        </Link>
      </div>
    </div>
  );
}
