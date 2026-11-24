"use client";

import React, { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { StudentProfile } from "@/lib/types";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { CheckCircle2, AlertCircle } from "lucide-react";

export default function ProfilePage() {
  const queryClient = useQueryClient();
  const { data: profile, isLoading } = useQuery<StudentProfile>({
    queryKey: ["profile"],
    queryFn: () => apiClient<StudentProfile>("/api/v1/profile/"),
  });

  const [formData, setFormData] = useState<Partial<StudentProfile>>({});
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    if (profile) {
      setFormData({
        college_name_override: profile.college_name_override || "",
        course: profile.course || "",
        branch: profile.branch || "",
        current_year: profile.current_year || 1,
        graduation_year: profile.graduation_year || 2026,
        state: profile.state || "",
        city: profile.city || "",
        target_job_role_title: profile.target_job_role_title || "",
        target_salary_min: profile.target_salary_min || "",
        target_salary_max: profile.target_salary_max || "",
        daily_study_minutes: profile.daily_study_minutes || 60,
        preferred_work_mode: profile.preferred_work_mode || "any",
        github_username: profile.github_username || "",
        linkedin_url: profile.linkedin_url || "",
      });
    }
  }, [profile]);

  const updateMutation = useMutation({
    mutationFn: (data: Partial<StudentProfile>) =>
      apiClient<StudentProfile>("/api/v1/profile/", {
        method: "PATCH",
        body: JSON.stringify(data),
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData(["profile"], updated);
      setSaveSuccess(true);
      setSaveError(null);
      setTimeout(() => setSaveSuccess(false), 3000);
    },
    onError: (err: any) => {
      setSaveError(err?.error?.message || "Failed to update profile.");
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    updateMutation.mutate(formData);
  };

  if (isLoading) {
    return <div className="p-8 text-center text-sm text-muted-foreground">Loading profile details...</div>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold tracking-tight">Student Profile</h2>
        <p className="text-sm text-muted-foreground mt-0.5">
          Manage your academic credentials, location, and career preferences.
        </p>
      </div>

      {saveSuccess && (
        <div
          role="status"
          className="p-3.5 text-xs text-green-700 dark:text-green-300 bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-800 rounded-lg flex items-center gap-2"
        >
          <CheckCircle2 className="w-4 h-4" />
          <span>Profile updated successfully.</span>
        </div>
      )}

      {saveError && (
        <div
          role="alert"
          className="p-3.5 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 rounded-lg flex items-center gap-2"
        >
          <AlertCircle className="w-4 h-4" />
          <span>{saveError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Academic Details */}
        <Card title="Academic Details" subtitle="Your institution and degree program">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="College / Institution"
              value={formData.college_name_override || ""}
              onChange={(e) => setFormData({ ...formData, college_name_override: e.target.value })}
              placeholder="e.g. Cochin University of Science & Technology"
            />
            <Input
              label="Degree / Course"
              value={formData.course || ""}
              onChange={(e) => setFormData({ ...formData, course: e.target.value })}
              placeholder="e.g. BTech, BCA, MCA, BSc CS"
            />
            <Input
              label="Branch / Specialization"
              value={formData.branch || ""}
              onChange={(e) => setFormData({ ...formData, branch: e.target.value })}
              placeholder="e.g. Computer Science and Engineering"
            />
            <div className="grid grid-cols-2 gap-2">
              <Input
                label="Current Year"
                type="number"
                min={1}
                max={5}
                value={formData.current_year || 1}
                onChange={(e) => setFormData({ ...formData, current_year: parseInt(e.target.value) || 1 })}
              />
              <Input
                label="Graduation Year"
                type="number"
                value={formData.graduation_year || 2026}
                onChange={(e) => setFormData({ ...formData, graduation_year: parseInt(e.target.value) || 2026 })}
              />
            </div>
          </div>
        </Card>

        {/* Career & Work Preferences */}
        <Card title="Career Aspirations" subtitle="Your target roles and compensation goals">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Target Career Role"
              value={formData.target_job_role_title || ""}
              onChange={(e) => setFormData({ ...formData, target_job_role_title: e.target.value })}
              placeholder="e.g. Backend Developer"
            />
            <div className="space-y-1.5">
              <label htmlFor="pref-work-mode" className="block text-sm font-medium text-foreground">
                Preferred Work Mode
              </label>
              <select
                id="pref-work-mode"
                value={formData.preferred_work_mode || "any"}
                onChange={(e) => setFormData({ ...formData, preferred_work_mode: e.target.value as any })}
                className="w-full px-3.5 py-2 text-sm rounded-lg border border-border bg-card text-card-foreground focus:outline-none focus:ring-2 focus:ring-primary"
              >
                <option value="any">Any / Flexible</option>
                <option value="remote">Remote Only</option>
                <option value="onsite">On-site</option>
                <option value="hybrid">Hybrid</option>
              </select>
            </div>
            <Input
              label="Target Min Annual Salary (INR)"
              type="number"
              step="10000"
              value={formData.target_salary_min || ""}
              onChange={(e) => setFormData({ ...formData, target_salary_min: e.target.value })}
              placeholder="e.g. 600000"
            />
            <Input
              label="Target Max Annual Salary (INR)"
              type="number"
              step="10000"
              value={formData.target_salary_max || ""}
              onChange={(e) => setFormData({ ...formData, target_salary_max: e.target.value })}
              placeholder="e.g. 1200000"
            />
            <Input
              label="Daily Available Study Time (minutes)"
              type="number"
              min={15}
              max={720}
              value={formData.daily_study_minutes || 60}
              onChange={(e) => setFormData({ ...formData, daily_study_minutes: parseInt(e.target.value) || 60 })}
              helperText="Roadmap tasks will be sized exactly to fit this budget."
            />
          </div>
        </Card>

        {/* Location & Profiles */}
        <Card title="Location & Links" subtitle="Your geography and external profiles">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="State"
              value={formData.state || ""}
              onChange={(e) => setFormData({ ...formData, state: e.target.value })}
              placeholder="e.g. Kerala, Karnataka, Maharashtra"
            />
            <Input
              label="City"
              value={formData.city || ""}
              onChange={(e) => setFormData({ ...formData, city: e.target.value })}
              placeholder="e.g. Kochi, Bengaluru, Pune"
            />
            <Input
              label="GitHub Username"
              value={formData.github_username || ""}
              onChange={(e) => setFormData({ ...formData, github_username: e.target.value })}
              placeholder="e.g. torvalds"
            />
            <Input
              label="LinkedIn URL"
              type="url"
              value={formData.linkedin_url || ""}
              onChange={(e) => setFormData({ ...formData, linkedin_url: e.target.value })}
              placeholder="https://linkedin.com/in/username"
            />
          </div>
        </Card>

        <div className="flex justify-end gap-3">
          <Button type="submit" isLoading={updateMutation.isPending}>
            Save Changes
          </Button>
        </div>
      </form>
    </div>
  );
}
