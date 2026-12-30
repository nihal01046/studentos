"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useAuth } from "@/lib/session";
import { apiClient } from "@/lib/api";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { ConnectedAccountsCard } from "@/components/settings/ConnectedAccountsCard";
import { CheckCircle2, AlertCircle, AlertTriangle, Download } from "lucide-react";

export default function SettingsPage() {
  const { user } = useAuth();

  // Password change state
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [pwLoading, setPwLoading] = useState(false);
  const [pwSuccess, setPwSuccess] = useState(false);
  const [pwError, setPwError] = useState<string | null>(null);

  // Data Export state (DPDP Right to Access)
  const [exportLoading, setExportLoading] = useState(false);
  const [exportMsg, setExportMsg] = useState<string | null>(null);
  const [exportErr, setExportErr] = useState<string | null>(null);

  // Account deletion state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteConfirmText, setDeleteConfirmText] = useState("");
  const [delLoading, setDelLoading] = useState(false);
  const [delError, setDelError] = useState<string | null>(null);

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwLoading(true);
    setPwError(null);
    setPwSuccess(false);

    if (newPassword !== confirmPassword) {
      setPwError("New passwords do not match.");
      setPwLoading(false);
      return;
    }

    try {
      await apiClient("/api/v1/auth/password/change/", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
          new_password_confirm: confirmPassword,
        }),
      });
      setPwSuccess(true);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    } catch (err: any) {
      setPwError(err?.error?.message || "Failed to change password.");
    } finally {
      setPwLoading(false);
    }
  };

  const handleAccountDelete = async (e: React.FormEvent) => {
    e.preventDefault();
    setDelLoading(true);
    setDelError(null);

    if (deleteConfirmText !== "DELETE") {
      setDelError("Please type DELETE exactly to confirm.");
      setDelLoading(false);
      return;
    }

    try {
      await apiClient("/api/v1/auth/account/", {
        method: "DELETE",
        body: JSON.stringify({
          password: deletePassword,
          confirmation: deleteConfirmText,
        }),
      });
      window.location.href = "/";
    } catch (err: any) {
      setDelError(err?.error?.message || "Failed to delete account. Please verify password.");
    } finally {
      setDelLoading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Account & Security</h2>
        <p className="text-sm text-muted-foreground mt-0.5">
          Manage your credentials, sessions, and account lifecycle.
        </p>
      </div>

      {/* Account Info (Read-only server fields) */}
      <Card title="Account Overview" subtitle="System-controlled security identifiers">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div className="p-3 rounded-lg border border-border bg-muted/30">
            <span className="text-xs text-muted-foreground block">Email Address</span>
            <span className="font-medium text-foreground">{user?.email}</span>
          </div>
          <div className="p-3 rounded-lg border border-border bg-muted/30">
            <span className="text-xs text-muted-foreground block">System Role</span>
            <span className="font-medium capitalize text-foreground">{user?.role}</span>
          </div>
          <div className="p-3 rounded-lg border border-border bg-muted/30">
            <span className="text-xs text-muted-foreground block">Subscription Plan</span>
            <span className="font-medium capitalize text-foreground">{user?.plan}</span>
          </div>
        </div>
      </Card>

      {/* Password Change */}
      <Card title="Change Password" subtitle="Updating will sign out all other devices">
        {pwSuccess && (
          <div
            role="status"
            className="p-3.5 mb-4 text-xs text-green-700 dark:text-green-300 bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-800 rounded-lg flex items-center gap-2"
          >
            <CheckCircle2 className="w-4 h-4" />
            <span>Password updated. All other active sessions have been invalidated.</span>
          </div>
        )}

        {pwError && (
          <div
            role="alert"
            className="p-3.5 mb-4 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg flex items-center gap-2"
          >
            <AlertCircle className="w-4 h-4" />
            <span>{pwError}</span>
          </div>
        )}

        <form onSubmit={handlePasswordChange} className="space-y-4 max-w-md">
          <Input
            label="Current Password"
            type="password"
            required
            autoComplete="current-password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
          />
          <Input
            label="New Password (min 8 characters)"
            type="password"
            required
            autoComplete="new-password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
          <Input
            label="Confirm New Password"
            type="password"
            required
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
          />
          <Button type="submit" isLoading={pwLoading}>
            Update Password
          </Button>
        </form>
      </Card>

      {/* Connected Accounts & Privacy Consent */}
      <ConnectedAccountsCard />

      {/* Your Data & DPDP Export */}
      <Card
        title="Your Data & Privacy Export"
        subtitle="Exercise your DPDP right to access or review full legal terms"
      >
        <div className="space-y-4">
          {exportErr && (
            <div
              role="alert"
              className="flex items-start gap-2.5 p-3 rounded-lg bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-900 text-red-700 dark:text-red-400 text-sm"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{exportErr}</span>
            </div>
          )}

          {exportMsg && (
            <div
              role="status"
              className="flex items-start gap-2.5 p-3 rounded-lg bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-900 text-green-800 dark:text-green-400 text-sm"
            >
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{exportMsg}</span>
            </div>
          )}

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h4 className="text-sm font-semibold text-foreground">Download My Data (JSON)</h4>
              <p className="text-xs text-muted-foreground mt-0.5">
                Exports your profile, skills, academics, resumes, interviews, linked accounts, and consent audit history. Passwords and tokens are never included.
              </p>
              <div className="flex flex-wrap gap-4 mt-2 text-xs">
                <Link href="/privacy" className="text-primary hover:underline font-medium">
                  Privacy Policy
                </Link>
                <Link href="/terms" className="text-primary hover:underline font-medium">
                  Terms of Service
                </Link>
              </div>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              isLoading={exportLoading}
              onClick={async () => {
                setExportLoading(true);
                setExportErr(null);
                setExportMsg(null);
                try {
                  const data = await apiClient<Record<string, unknown>>("/api/v1/auth/export/");
                  const blob = new Blob([JSON.stringify(data, null, 2)], {
                    type: "application/json",
                  });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement("a");
                  const datePart = new Date().toISOString().slice(0, 10);
                  a.href = url;
                  a.download = `go-studentos-data-export-${datePart}.json`;
                  document.body.appendChild(a);
                  a.click();
                  a.remove();
                  URL.revokeObjectURL(url);
                  setExportMsg("Downloaded your GO StudentOS JSON data export.");
                } catch (err: any) {
                  setExportErr(err?.error?.message || "Failed to export account data.");
                } finally {
                  setExportLoading(false);
                }
              }}
              className="shrink-0"
            >
              <Download className="w-3.5 h-3.5" />
              Download My Data (JSON)
            </Button>
          </div>
        </div>
      </Card>

      {/* Danger Zone: Account Deletion */}
      <Card
        title="Danger Zone"
        subtitle="Irreversible account actions"
        className="border-red-200 dark:border-red-950"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h4 className="text-sm font-semibold text-foreground">Delete Account</h4>
            <p className="text-xs text-muted-foreground mt-0.5">
              Permanently anonymizes your personal information (PII) and revokes all sessions.
            </p>
          </div>
          <Button
            variant="danger"
            size="sm"
            onClick={() => setShowDeleteModal(true)}
          >
            Delete Account...
          </Button>
        </div>
      </Card>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
          onKeyDown={(e) => e.key === "Escape" && setShowDeleteModal(false)}
        >
          <div className="bg-card text-card-foreground rounded-xl border border-red-200 dark:border-red-900 max-w-md w-full p-6 shadow-2xl">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2.5 rounded-full bg-red-100 dark:bg-red-950 text-red-600 dark:text-red-400">
                <AlertTriangle className="w-5 h-5" />
              </div>
              <div>
                <h3 id="delete-dialog-title" className="font-bold text-base text-red-600 dark:text-red-400">
                  Delete GO StudentOS Account
                </h3>
                <p className="text-xs text-muted-foreground">This action cannot be undone.</p>
              </div>
            </div>

            {delError && (
              <div
                role="alert"
                className="p-3 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/50 border border-red-200 rounded-lg mb-4"
              >
                {delError}
              </div>
            )}

            <form onSubmit={handleAccountDelete} className="space-y-4">
              <p className="text-xs text-muted-foreground leading-relaxed">
                To confirm deletion, please enter your password and type <strong className="text-foreground font-mono">DELETE</strong> in the box below.
              </p>

              <Input
                label="Your Password"
                type="password"
                required
                value={deletePassword}
                onChange={(e) => setDeletePassword(e.target.value)}
              />

              <Input
                label="Type DELETE to confirm"
                required
                placeholder="DELETE"
                value={deleteConfirmText}
                onChange={(e) => setDeleteConfirmText(e.target.value)}
              />

              <div className="flex justify-end gap-2 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setShowDeleteModal(false)}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant="danger"
                  size="sm"
                  isLoading={delLoading}
                >
                  Confirm Permanent Deletion
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
