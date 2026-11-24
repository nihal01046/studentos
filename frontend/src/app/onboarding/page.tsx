"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import { OnboardingSummary, StudentProfile } from "@/lib/types";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Card } from "@/components/ui/Card";
import { PhaseBadge } from "@/components/layout/PhaseBadge";
import {
  CheckCircle2,
  ChevronRight,
  ChevronLeft,
  Info,
  AlertCircle,
  Sparkles,
} from "lucide-react";

export default function OnboardingPage() {
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: onboarding, isLoading } = useQuery<OnboardingSummary>({
    queryKey: ["profile", "onboarding"],
    queryFn: () => apiClient<OnboardingSummary>("/api/v1/profile/onboarding/"),
  });

  const [activeStep, setActiveStep] = useState<number>(1);
  const [stepData, setStepData] = useState<Record<string, any>>({});
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Sync active step when onboarding summary loads
  React.useEffect(() => {
    if (onboarding) {
      setActiveStep(onboarding.current_step);
    }
  }, [onboarding]);

  const saveStepMutation = useMutation({
    mutationFn: ({ step, data }: { step: number; data: any }) =>
      apiClient("/api/v1/profile/onboarding/step/", {
        method: "POST",
        body: JSON.stringify({ step, data }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile", "onboarding"] });
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      setErrorMsg(null);
      if (activeStep < 15) {
        setActiveStep((prev) => prev + 1);
        setStepData({});
      }
    },
    onError: (err: any) => {
      setErrorMsg(err?.error?.message || "Failed to save step.");
    },
  });

  const completeMutation = useMutation({
    mutationFn: () =>
      apiClient("/api/v1/profile/onboarding/complete/", {
        method: "POST",
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile", "onboarding"] });
      queryClient.invalidateQueries({ queryKey: ["profile"] });
      router.push("/dashboard");
    },
    onError: (err: any) => {
      const details = err?.error?.details;
      if (details?.missing_titles) {
        setErrorMsg(
          `Cannot complete onboarding. Please complete: ${details.missing_titles.join(", ")}`
        );
      } else {
        setErrorMsg(err?.error?.message || "Cannot complete onboarding.");
      }
    },
  });

  const handleNext = (e: React.FormEvent) => {
    e.preventDefault();
    saveStepMutation.mutate({ step: activeStep, data: stepData });
  };

  const handleSkip = () => {
    // Record step as skipped with empty or deferred payload
    saveStepMutation.mutate({
      step: activeStep,
      data: { skipped: true },
    });
  };

  if (isLoading || !onboarding) {
    return <div className="p-8 text-center text-sm text-muted-foreground">Loading onboarding progress...</div>;
  }

  const currentMeta = onboarding.steps.find((s) => s.number === activeStep) || onboarding.steps[0];

  return (
    <div className="min-h-screen bg-muted/30 py-8 px-4 sm:px-6">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Top Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Student Profile Setup</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              15-step career profile. Resumable at any point.
            </p>
          </div>
          <div className="text-xs text-muted-foreground bg-card border border-border px-3 py-1.5 rounded-lg inline-flex items-center gap-2">
            <span>Progress:</span>
            <span className="font-semibold text-foreground">
              {onboarding.completed_steps.length} / 15 steps completed
            </span>
          </div>
        </div>

        {/* Stepper Grid Bar */}
        <div className="bg-card border border-border rounded-xl p-3 flex gap-1.5 overflow-x-auto">
          {onboarding.steps.map((step) => {
            const isCompleted = onboarding.completed_steps.includes(step.number);
            const isCurrent = step.number === activeStep;

            return (
              <button
                key={step.number}
                type="button"
                onClick={() => {
                  setActiveStep(step.number);
                  setStepData({});
                  setErrorMsg(null);
                }}
                className={`flex-1 min-w-[36px] py-2 px-1 text-center rounded-lg text-xs font-medium transition-colors shrink-0 ${
                  isCurrent
                    ? "bg-primary text-primary-foreground font-bold shadow-sm"
                    : isCompleted
                    ? "bg-primary/10 text-primary hover:bg-primary/20"
                    : "bg-muted text-muted-foreground hover:bg-muted/80"
                }`}
                title={`Step ${step.number}: ${step.title}`}
              >
                {step.number}
              </button>
            );
          })}
        </div>

        {/* Error message */}
        {errorMsg && (
          <div
            role="alert"
            className="p-3.5 text-xs text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-900 rounded-lg flex items-center gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Active Step Card */}
        <Card
          title={`Step ${currentMeta.number}: ${currentMeta.title}`}
          subtitle={
            currentMeta.required
              ? "Required step for profile personalization"
              : currentMeta.deferred
              ? "Deferred module"
              : "Optional step"
          }
          action={
            currentMeta.deferred ? (
              <PhaseBadge phase={currentMeta.number === 13 ? 5 : 3} />
            ) : currentMeta.required ? (
              <span className="text-[11px] font-semibold text-primary px-2 py-0.5 rounded bg-primary/10">
                Required
              </span>
            ) : (
              <span className="text-[11px] text-muted-foreground px-2 py-0.5 rounded bg-muted">
                Optional
              </span>
            )
          }
        >
          {/* Deferred Step Notice (Steps 13 & 15) */}
          {currentMeta.deferred ? (
            <div className="py-6 px-4 text-center space-y-4">
              <div className="w-12 h-12 rounded-full bg-amber-100 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400 flex items-center justify-center mx-auto">
                <Info className="w-6 h-6" />
              </div>
              <div className="max-w-md mx-auto space-y-1.5">
                <h4 className="font-semibold text-base text-foreground">
                  {currentMeta.deferred_note}
                </h4>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  This feature arrives in a later development phase. As part of our honesty contract, we do not present simulated or placeholder upload forms before the underlying module is built.
                </p>
              </div>
              <div className="pt-2">
                <Button onClick={handleSkip}>Skip for now</Button>
              </div>
            </div>
          ) : (
            /* Active Form for Non-Deferred Steps */
            <form onSubmit={handleNext} className="space-y-4 pt-2">
              {activeStep === 1 && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <Input
                      label="First Name"
                      required
                      placeholder="Aarav"
                      value={stepData.first_name || ""}
                      onChange={(e) => setStepData({ ...stepData, first_name: e.target.value })}
                    />
                    <Input
                      label="Last Name"
                      placeholder="Nair"
                      value={stepData.last_name || ""}
                      onChange={(e) => setStepData({ ...stepData, last_name: e.target.value })}
                    />
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <Input
                      label="State"
                      required
                      placeholder="e.g. Kerala, Karnataka, Maharashtra"
                      value={stepData.state || ""}
                      onChange={(e) => setStepData({ ...stepData, state: e.target.value })}
                    />
                    <Input
                      label="City"
                      placeholder="e.g. Kochi, Thiruvananthapuram"
                      value={stepData.city || ""}
                      onChange={(e) => setStepData({ ...stepData, city: e.target.value })}
                    />
                  </div>
                </div>
              )}

              {activeStep === 2 && (
                <div className="space-y-4">
                  <Input
                    label="College Name"
                    required
                    placeholder="e.g. Cochin University of Science & Technology"
                    value={stepData.college_name || ""}
                    onChange={(e) => setStepData({ ...stepData, college_name: e.target.value })}
                  />
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <Input
                      label="Degree / Course"
                      required
                      placeholder="e.g. BTech, BCA, BSc CS, MCA"
                      value={stepData.course || ""}
                      onChange={(e) => setStepData({ ...stepData, course: e.target.value })}
                    />
                    <Input
                      label="Branch / Stream"
                      placeholder="e.g. Computer Science & Engineering"
                      value={stepData.branch || ""}
                      onChange={(e) => setStepData({ ...stepData, branch: e.target.value })}
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <Input
                      label="Current Academic Year (1-5)"
                      type="number"
                      min={1}
                      max={5}
                      required
                      value={stepData.current_year || 1}
                      onChange={(e) => setStepData({ ...stepData, current_year: parseInt(e.target.value) || 1 })}
                    />
                    <Input
                      label="Expected Graduation Year"
                      type="number"
                      value={stepData.graduation_year || 2026}
                      onChange={(e) => setStepData({ ...stepData, graduation_year: parseInt(e.target.value) || 2026 })}
                    />
                  </div>
                </div>
              )}

              {activeStep === 3 && (
                <div className="space-y-4">
                  <p className="text-xs text-muted-foreground">
                    Enter one or more primary skills you are currently learning or know:
                  </p>
                  <Input
                    label="Primary Technical Skill"
                    required
                    placeholder="e.g. Python, Java, JavaScript, React, SQL"
                    value={stepData.primary_skill || ""}
                    onChange={(e) => {
                      const name = e.target.value;
                      setStepData({
                        ...stepData,
                        primary_skill: name,
                        skills: [{ name, level: 70 }],
                      });
                    }}
                  />
                </div>
              )}

              {activeStep === 4 && (
                <div className="space-y-4">
                  <p className="text-xs text-muted-foreground">
                    What areas of computing or software engineering interest you most?
                  </p>
                  <Input
                    label="Primary Career Interest"
                    required
                    placeholder="e.g. Backend Development, Data Science, Cloud Infrastructure"
                    value={stepData.primary_interest || ""}
                    onChange={(e) => {
                      const val = e.target.value;
                      setStepData({
                        ...stepData,
                        primary_interest: val,
                        interests: [val],
                      });
                    }}
                  />
                </div>
              )}

              {activeStep === 5 && (
                <div className="space-y-4">
                  <Input
                    label="Target Job Role"
                    required
                    placeholder="e.g. Backend Developer, Frontend Developer, Data Analyst"
                    value={stepData.target_role || ""}
                    onChange={(e) => setStepData({ ...stepData, target_role: e.target.value })}
                  />
                </div>
              )}

              {activeStep === 6 && (
                <div className="grid grid-cols-2 gap-4">
                  <Input
                    label="Min Salary Expectation (INR)"
                    type="number"
                    step="10000"
                    placeholder="600000"
                    value={stepData.min_salary || ""}
                    onChange={(e) => setStepData({ ...stepData, min_salary: e.target.value })}
                  />
                  <Input
                    label="Max Salary Expectation (INR)"
                    type="number"
                    step="10000"
                    placeholder="1200000"
                    value={stepData.max_salary || ""}
                    onChange={(e) => setStepData({ ...stepData, max_salary: e.target.value })}
                  />
                </div>
              )}

              {activeStep === 7 && (
                <div className="space-y-4">
                  <div className="space-y-1.5">
                    <label htmlFor="onb-work-mode" className="block text-sm font-medium text-foreground">
                      Preferred Work Mode
                    </label>
                    <select
                      id="onb-work-mode"
                      value={stepData.work_mode || "any"}
                      onChange={(e) => setStepData({ ...stepData, work_mode: e.target.value })}
                      className="w-full px-3.5 py-2 text-sm rounded-lg border border-border bg-card text-card-foreground"
                    >
                      <option value="any">Any / Flexible</option>
                      <option value="remote">Remote Only</option>
                      <option value="onsite">On-site</option>
                      <option value="hybrid">Hybrid</option>
                    </select>
                  </div>
                </div>
              )}

              {activeStep === 8 && (
                <div className="space-y-4">
                  <Input
                    label="Daily Study Time (minutes)"
                    type="number"
                    min={15}
                    max={720}
                    value={stepData.daily_study_minutes || 60}
                    onChange={(e) => setStepData({ ...stepData, daily_study_minutes: parseInt(e.target.value) || 60 })}
                  />
                </div>
              )}

              {activeStep === 9 && (
                <div className="space-y-4">
                  <Input
                    label="Project Title"
                    placeholder="e.g. StudentOS Career Dashboard"
                    value={stepData.project_title || ""}
                    onChange={(e) => setStepData({ ...stepData, project_title: e.target.value })}
                  />
                </div>
              )}

              {activeStep === 10 && (
                <div className="space-y-4">
                  <Input
                    label="Internship / Certification"
                    placeholder="e.g. Web Development Intern at XYZ"
                    value={stepData.experience || ""}
                    onChange={(e) => setStepData({ ...stepData, experience: e.target.value })}
                  />
                </div>
              )}

              {activeStep === 11 && (
                <div className="space-y-4">
                  <Input
                    label="GitHub Username"
                    placeholder="e.g. octocat"
                    value={stepData.github_username || ""}
                    onChange={(e) => setStepData({ ...stepData, github_username: e.target.value })}
                  />
                </div>
              )}

              {activeStep === 12 && (
                <div className="space-y-4">
                  <Input
                    label="LinkedIn Profile URL"
                    type="url"
                    placeholder="https://linkedin.com/in/username"
                    value={stepData.linkedin_url || ""}
                    onChange={(e) => setStepData({ ...stepData, linkedin_url: e.target.value })}
                  />
                </div>
              )}

              {activeStep === 14 && (
                <div className="space-y-4">
                  <Input
                    label="Key Academic Subjects"
                    placeholder="e.g. Data Structures, DBMS, Operating Systems"
                    value={stepData.subjects || ""}
                    onChange={(e) => setStepData({ ...stepData, subjects: e.target.value })}
                  />
                </div>
              )}

              {/* Navigation Actions */}
              <div className="flex items-center justify-between pt-4 border-t border-border mt-6">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={activeStep <= 1}
                  onClick={() => setActiveStep((prev) => Math.max(1, prev - 1))}
                >
                  <ChevronLeft className="w-4 h-4 mr-1" />
                  Previous
                </Button>

                <div className="flex items-center gap-2">
                  {!currentMeta.required && (
                    <Button type="button" variant="ghost" size="sm" onClick={handleSkip}>
                      Skip step
                    </Button>
                  )}
                  <Button type="submit" size="sm" isLoading={saveStepMutation.isPending}>
                    Save and Continue
                    <ChevronRight className="w-4 h-4 ml-1" />
                  </Button>
                </div>
              </div>
            </form>
          )}
        </Card>

        {/* Complete Onboarding Bar */}
        <div className="flex items-center justify-between p-4 rounded-xl border border-border bg-card">
          <div>
            <h4 className="text-sm font-semibold">Ready to finish?</h4>
            <p className="text-xs text-muted-foreground">
              {onboarding.missing_required.length === 0
                ? "All required steps are completed. You can complete onboarding now."
                : `Missing ${onboarding.missing_required.length} required step(s) to finalize.`}
            </p>
          </div>
          <Button
            size="sm"
            onClick={() => completeMutation.mutate()}
            isLoading={completeMutation.isPending}
            disabled={onboarding.missing_required.length > 0}
          >
            Complete Onboarding
          </Button>
        </div>
      </div>
    </div>
  );
}
