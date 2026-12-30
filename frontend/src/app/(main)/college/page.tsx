"use client";

import React, { useState, useEffect } from "react";
import {
  Building2,
  Users,
  GraduationCap,
  Briefcase,
  AlertTriangle,
  Award,
  ChevronRight,
  PlusCircle,
  CheckCircle2,
  Calendar,
  Sparkles,
  BarChart3,
  ShieldAlert,
  ArrowUpRight,
  TrendingUp,
  Activity,
  FileText,
  Bot,
  Code2,
} from "lucide-react";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/badge";
import { apiClient } from "@/lib/api";
import { useAuth } from "@/lib/session";

interface QuartileInfo {
  count: number;
  percentage: number;
}

interface CohortDistribution {
  total_students: number;
  average_readiness: number;
  median_readiness: number;
  quartiles: {
    "0_25": QuartileInfo;
    "26_50": QuartileInfo;
    "51_75": QuartileInfo;
    "76_100": QuartileInfo;
  };
  small_sample_warning: boolean;
}

interface SkillGapItem {
  skill_name: string;
  students_affected_count?: number;
  affected_students_count: number;
  prevalence_percentage?: number;
  percentage: number;
}

interface CohortAnalytics {
  college_name: string;
  distribution: CohortDistribution;
  top_skill_gaps: SkillGapItem[];
}

interface PlacementDrive {
  id: string;
  college_name?: string;
  company_name: string;
  role_title: string;
  drive_date: string;
  eligible_courses: string[];
  minimum_readiness_score: number;
  package_lpa: number | null;
  status: string;
  description: string;
  applications_count: number;
  created_at: string;
}

interface AdminMetrics {
  total_registered_users: number;
  total_student_profiles: number;
  total_resumes_generated: number;
  total_mock_interviews: number;
  total_dsa_submissions: number;
  total_verified_jobs: number;
  total_job_applications: number;
  total_placement_drives: number;
  total_drive_applications: number;
}

interface VerifiedCollegeOption {
  id: number;
  name: string;
  city: string;
  state: string;
}

interface ProvisionedTPOItem {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  is_email_verified: boolean;
  college_id: number | null;
  college_name: string | null;
}

function getCollegeError(err: any, fallback: string): string {
  if (err?.error?.message) return err.error.message;
  if (err?.message) return err.message;
  return fallback;
}

export default function CollegeTPOPage() {
  const { user } = useAuth();
  const canManageDrives = user?.role === "tpo" || user?.role === "admin";
  const canViewAdminMetrics = user?.role === "admin";

  const [activeTab, setActiveTab] = useState<"cohort" | "drives" | "admin">("cohort");
  const [cohortData, setCohortData] = useState<CohortAnalytics | null>(null);
  const [drives, setDrives] = useState<PlacementDrive[]>([]);
  const [adminMetrics, setAdminMetrics] = useState<AdminMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  // Drive Application Modal State
  const [applyingDriveId, setApplyingDriveId] = useState<string | null>(null);
  const [applyNotes, setApplyNotes] = useState("");
  const [applySubmitting, setApplySubmitting] = useState(false);
  const [applySuccessMsg, setApplySuccessMsg] = useState<string | null>(null);

  // New Drive Modal State
  const [showNewDriveModal, setShowNewDriveModal] = useState(false);
  const [newCompany, setNewCompany] = useState("");
  const [newRole, setNewRole] = useState("");
  const [newDate, setNewDate] = useState("");
  const [newPackage, setNewPackage] = useState("");
  const [newMinReadiness, setNewMinReadiness] = useState("50");
  const [newCourses, setNewCourses] = useState("BCA, BSc CS, BTech, MCA");
  const [newDesc, setNewDesc] = useState("");
  const [creatingDrive, setCreatingDrive] = useState(false);

  // Admin TPO Provisioning State
  const [verifiedColleges, setVerifiedColleges] = useState<VerifiedCollegeOption[]>([]);
  const [provisionedTpos, setProvisionedTpos] = useState<ProvisionedTPOItem[]>([]);
  const [tpoEmail, setTpoEmail] = useState("");
  const [tpoCollegeId, setTpoCollegeId] = useState("");
  const [tpoVerifyEmail, setTpoVerifyEmail] = useState(true);
  const [provisioningTpo, setProvisioningTpo] = useState(false);

  useEffect(() => {
    void fetchData();
  }, [canViewAdminMetrics]);

  useEffect(() => {
    if (!applyingDriveId && !showNewDriveModal) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setApplyingDriveId(null);
        setShowNewDriveModal(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [applyingDriveId, showNewDriveModal]);

  const fetchData = async () => {
    setLoading(true);
    setError(null);

    const requests: [
      Promise<CohortAnalytics>,
      Promise<PlacementDrive[]>,
      Promise<AdminMetrics | null>,
      Promise<{ results?: VerifiedCollegeOption[] } | VerifiedCollegeOption[] | null>,
      Promise<{ tpos: ProvisionedTPOItem[] } | null>,
    ] = [
      apiClient<CohortAnalytics>("/api/v1/college/cohort/"),
      apiClient<PlacementDrive[]>("/api/v1/college/drives/"),
      canViewAdminMetrics
        ? apiClient<AdminMetrics>("/api/v1/admin/metrics/")
        : Promise.resolve(null),
      canViewAdminMetrics
        ? apiClient<{ results?: VerifiedCollegeOption[] } | VerifiedCollegeOption[]>(
            "/api/v1/profile/reference/colleges/"
          )
        : Promise.resolve(null),
      canViewAdminMetrics
        ? apiClient<{ tpos: ProvisionedTPOItem[] }>("/api/v1/admin/tpo/provision/")
        : Promise.resolve(null),
    ];

    const [cohortRes, drivesRes, adminRes, collegesRes, tposRes] = await Promise.allSettled(requests);

    if (cohortRes.status === "fulfilled") {
      setCohortData(cohortRes.value);
    } else {
      setError(getCollegeError(cohortRes.reason, "Failed to load cohort analytics."));
    }

    if (drivesRes.status === "fulfilled") {
      setDrives(Array.isArray(drivesRes.value) ? drivesRes.value : []);
    } else if (!error) {
      setError(getCollegeError(drivesRes.reason, "Failed to load placement drives."));
    }

    if (adminRes.status === "fulfilled") {
      setAdminMetrics(adminRes.value);
    } else {
      setAdminMetrics(null);
    }

    if (collegesRes.status === "fulfilled" && collegesRes.value) {
      const colData = collegesRes.value;
      const list = Array.isArray(colData) ? colData : colData.results || [];
      setVerifiedColleges(list);
      if (list.length > 0 && !tpoCollegeId) {
        setTpoCollegeId(String(list[0].id));
      }
    }

    if (tposRes.status === "fulfilled" && tposRes.value?.tpos) {
      setProvisionedTpos(tposRes.value.tpos);
    }

    setLoading(false);
  };

  const handleProvisionTpo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tpoEmail.trim() || !tpoCollegeId) return;
    setProvisioningTpo(true);
    setActionError(null);
    setActionSuccess(null);
    try {
      const res = await apiClient<{ email: string; college_name: string }>(
        "/api/v1/admin/tpo/provision/",
        {
          method: "POST",
          body: JSON.stringify({
            email: tpoEmail.trim(),
            college_id: Number(tpoCollegeId),
            verify_email: tpoVerifyEmail,
          }),
        }
      );
      setActionSuccess(`Assigned TPO role for ${res.email} at ${res.college_name}.`);
      setTpoEmail("");
      await fetchData();
    } catch (err: any) {
      setActionError(getCollegeError(err, "Failed to assign TPO role."));
    } finally {
      setProvisioningTpo(false);
    }
  };

  const handleApplyDrive = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!applyingDriveId) return;

    setApplySubmitting(true);
    setActionError(null);
    try {
      await apiClient(`/api/v1/college/drives/${applyingDriveId}/apply/`, {
        method: "POST",
        body: JSON.stringify({ notes: applyNotes }),
      });

      setApplySuccessMsg("Successfully submitted your application for this campus drive!");
      setTimeout(() => {
        setApplyingDriveId(null);
        setApplyNotes("");
        setApplySuccessMsg(null);
        void fetchData();
      }, 900);
    } catch (err: any) {
      setActionError(getCollegeError(err, "Failed to apply for placement drive."));
    } finally {
      setApplySubmitting(false);
    }
  };

  const handleCreateDrive = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreatingDrive(true);
    setActionError(null);
    setActionSuccess(null);
    try {
      const eligibleList = newCourses
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean);

      await apiClient("/api/v1/college/drives/", {
        method: "POST",
        body: JSON.stringify({
          company_name: newCompany,
          role_title: newRole,
          drive_date: newDate,
          package_lpa: newPackage ? parseFloat(newPackage) : null,
          minimum_readiness_score: parseFloat(newMinReadiness) || 50.0,
          eligible_courses: eligibleList,
          description: newDesc,
          status: "upcoming",
        }),
      });

      setShowNewDriveModal(false);
      setNewCompany("");
      setNewRole("");
      setNewDate("");
      setNewPackage("");
      setNewDesc("");
      setActionSuccess("Campus placement drive published.");
      await fetchData();
    } catch (err: any) {
      setActionError(getCollegeError(err, "Failed to create drive."));
    } finally {
      setCreatingDrive(false);
    }
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-foreground">
              College &amp; Institutional Hub
            </h1>
            <Badge variant="outline" className="font-medium">
              College Scoped
            </Badge>
          </div>
          <p className="text-sm text-muted-foreground mt-1">
            Privacy-preserving cohort readiness, institutional skill gaps, and campus placement drives.
          </p>
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center bg-muted p-1 rounded-xl self-start md:self-auto border border-border">
          <button
            onClick={() => setActiveTab("cohort")}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              activeTab === "cohort"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Cohort Analytics
          </button>
          <button
            onClick={() => setActiveTab("drives")}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              activeTab === "drives"
                ? "bg-card text-foreground shadow-sm"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Placement Drives
          </button>
          {canViewAdminMetrics && (
            <button
              onClick={() => setActiveTab("admin")}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
                activeTab === "admin"
                  ? "bg-card text-foreground shadow-sm"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              Platform Admin
            </button>
          )}
        </div>
      </div>

      {actionError && (
        <div
          role="alert"
          className="rounded-lg border border-red-300 bg-red-50 dark:bg-red-950/30 p-3.5 text-sm text-red-800 dark:text-red-300 flex items-center gap-2"
        >
          <ShieldAlert className="w-4 h-4 flex-shrink-0" />
          <span>{actionError}</span>
        </div>
      )}

      {actionSuccess && (
        <div
          role="status"
          className="rounded-lg border border-green-300 bg-green-50 dark:bg-green-950/30 p-3.5 text-sm text-green-800 dark:text-green-300 flex items-center gap-2"
        >
          <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
          <span>{actionSuccess}</span>
        </div>
      )}

      {loading ? (
        <div className="p-12 text-center text-neutral-500">
          <Activity className="w-8 h-8 mx-auto animate-spin text-neutral-400 mb-3" />
          <p className="text-sm">Aggregating institutional metrics...</p>
        </div>
      ) : error ? (
        <Card className="border-red-200 bg-red-50/50 dark:bg-red-950/20 text-red-700 dark:text-red-400 p-6">
          <div className="flex items-center gap-3">
            <ShieldAlert className="w-5 h-5 flex-shrink-0" />
            <p className="text-sm font-medium">{error}</p>
          </div>
        </Card>
      ) : (
        <>
          {/* TAB 1: COHORT ANALYTICS */}
          {activeTab === "cohort" && cohortData && (
            <div className="space-y-6">
              {/* Institution Banner */}
              <div className="p-4 sm:p-6 bg-gradient-to-r from-blue-500/10 via-indigo-500/10 to-transparent border border-blue-500/20 rounded-2xl flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <Building2 className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                    <h2 className="text-lg sm:text-xl font-bold text-neutral-900 dark:text-neutral-50">
                      {cohortData.college_name}
                    </h2>
                  </div>
                  <p className="text-xs sm:text-sm text-neutral-600 dark:text-neutral-400 mt-1">
                    Differential cohort metrics computed with strict PII anonymization.
                  </p>
                </div>

                {cohortData.distribution.small_sample_warning && (
                  <div className="flex items-center gap-2 bg-amber-500/10 border border-amber-500/30 text-amber-700 dark:text-amber-400 px-3 py-2 rounded-xl text-xs">
                    <AlertTriangle className="w-4 h-4 flex-shrink-0" />
                    <span>Cohort has &lt; 5 students. Indicative distribution only.</span>
                  </div>
                )}
              </div>

              {/* Top 3 KPI Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <Card className="border-neutral-200 dark:border-neutral-800">
                  <CardContent className="p-5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-neutral-500 dark:text-neutral-400">
                        Total Cohort Students
                      </span>
                      <Users className="w-4 h-4 text-neutral-400" />
                    </div>
                    <div className="text-2xl sm:text-3xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                      {cohortData.distribution.total_students}
                    </div>
                    <p className="text-xs text-neutral-500 mt-1">Enrolled and active in batch</p>
                  </CardContent>
                </Card>

                <Card className="border-neutral-200 dark:border-neutral-800">
                  <CardContent className="p-5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-neutral-500 dark:text-neutral-400">
                        Mean Readiness Score
                      </span>
                      <TrendingUp className="w-4 h-4 text-emerald-500" />
                    </div>
                    <div className="text-2xl sm:text-3xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                      {cohortData.distribution.average_readiness}%
                    </div>
                    <p className="text-xs text-neutral-500 mt-1">Cohort weighted average</p>
                  </CardContent>
                </Card>

                <Card className="border-neutral-200 dark:border-neutral-800">
                  <CardContent className="p-5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-medium text-neutral-500 dark:text-neutral-400">
                        Median Readiness Score
                      </span>
                      <Award className="w-4 h-4 text-indigo-500" />
                    </div>
                    <div className="text-2xl sm:text-3xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                      {cohortData.distribution.median_readiness}%
                    </div>
                    <p className="text-xs text-neutral-500 mt-1">50th percentile benchmark</p>
                  </CardContent>
                </Card>
              </div>

              {/* Readiness Quartile Distribution */}
              <Card className="border-neutral-200 dark:border-neutral-800">
                <CardHeader>
                  <CardTitle className="text-base font-semibold flex items-center justify-between">
                    <span className="flex items-center gap-2">
                      <BarChart3 className="w-4 h-4 text-neutral-500" />
                      Readiness Score Distribution (Quartiles)
                    </span>
                    <span className="text-xs font-normal text-neutral-500">
                      Evaluated across active targets
                    </span>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                    {/* Q1 */}
                    <div className="p-4 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700/60">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-rose-600 dark:text-rose-400">
                          0% - 25% (Foundational)
                        </span>
                        <Badge variant="outline" className="text-xs">
                          {cohortData.distribution.quartiles["0_25"].percentage}%
                        </Badge>
                      </div>
                      <div className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {cohortData.distribution.quartiles["0_25"].count}
                        <span className="text-xs font-normal text-neutral-500 ml-1">students</span>
                      </div>
                      <div className="w-full bg-neutral-200 dark:bg-neutral-700 h-2 rounded-full overflow-hidden mt-3">
                        <div
                          className="bg-rose-500 h-full rounded-full transition-all"
                          style={{
                            width: `${Math.min(100, cohortData.distribution.quartiles["0_25"].percentage)}%`,
                          }}
                        />
                      </div>
                    </div>

                    {/* Q2 */}
                    <div className="p-4 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700/60">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-amber-600 dark:text-amber-400">
                          26% - 50% (Developing)
                        </span>
                        <Badge variant="outline" className="text-xs">
                          {cohortData.distribution.quartiles["26_50"].percentage}%
                        </Badge>
                      </div>
                      <div className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {cohortData.distribution.quartiles["26_50"].count}
                        <span className="text-xs font-normal text-neutral-500 ml-1">students</span>
                      </div>
                      <div className="w-full bg-neutral-200 dark:bg-neutral-700 h-2 rounded-full overflow-hidden mt-3">
                        <div
                          className="bg-amber-500 h-full rounded-full transition-all"
                          style={{
                            width: `${Math.min(100, cohortData.distribution.quartiles["26_50"].percentage)}%`,
                          }}
                        />
                      </div>
                    </div>

                    {/* Q3 */}
                    <div className="p-4 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700/60">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-blue-600 dark:text-blue-400">
                          51% - 75% (Interview Ready)
                        </span>
                        <Badge variant="outline" className="text-xs">
                          {cohortData.distribution.quartiles["51_75"].percentage}%
                        </Badge>
                      </div>
                      <div className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {cohortData.distribution.quartiles["51_75"].count}
                        <span className="text-xs font-normal text-neutral-500 ml-1">students</span>
                      </div>
                      <div className="w-full bg-neutral-200 dark:bg-neutral-700 h-2 rounded-full overflow-hidden mt-3">
                        <div
                          className="bg-blue-500 h-full rounded-full transition-all"
                          style={{
                            width: `${Math.min(100, cohortData.distribution.quartiles["51_75"].percentage)}%`,
                          }}
                        />
                      </div>
                    </div>

                    {/* Q4 */}
                    <div className="p-4 rounded-xl bg-neutral-50 dark:bg-neutral-800/50 border border-neutral-200 dark:border-neutral-700/60">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                          76% - 100% (Placement Star)
                        </span>
                        <Badge variant="outline" className="text-xs">
                          {cohortData.distribution.quartiles["76_100"].percentage}%
                        </Badge>
                      </div>
                      <div className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {cohortData.distribution.quartiles["76_100"].count}
                        <span className="text-xs font-normal text-neutral-500 ml-1">students</span>
                      </div>
                      <div className="w-full bg-neutral-200 dark:bg-neutral-700 h-2 rounded-full overflow-hidden mt-3">
                        <div
                          className="bg-emerald-500 h-full rounded-full transition-all"
                          style={{
                            width: `${Math.min(100, cohortData.distribution.quartiles["76_100"].percentage)}%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Institutional Skill Gaps */}
              <Card className="border-neutral-200 dark:border-neutral-800">
                <CardHeader>
                  <CardTitle className="text-base font-semibold flex items-center justify-between">
                    <span className="flex items-center gap-2">
                      <Sparkles className="w-4 h-4 text-amber-500" />
                      Priority Institutional Skill Gaps
                    </span>
                    <span className="text-xs font-normal text-neutral-500">
                      Derived from role targets across all enrolled students
                    </span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {cohortData.top_skill_gaps.length === 0 ? (
                    <div className="py-8 text-center text-sm text-neutral-500">
                      No cohort-level skill gaps identified. All active students meet their target role requirements!
                    </div>
                  ) : (
                    <div className="divide-y divide-neutral-100 dark:divide-neutral-800">
                      {cohortData.top_skill_gaps.map((gap, idx) => (
                        <div
                          key={`${gap.skill_name}-${idx}`}
                          className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                        >
                          <div className="flex items-center gap-3">
                            <span className="w-6 h-6 rounded-full bg-neutral-100 dark:bg-neutral-800 text-xs font-bold flex items-center justify-center text-neutral-600 dark:text-neutral-300">
                              {idx + 1}
                            </span>
                            <div>
                              <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100">
                                {gap.skill_name}
                              </p>
                              <p className="text-xs text-neutral-500">
                                Recommended for college workshops or laboratory sessions
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center gap-3">
                            <span className="text-xs font-medium text-neutral-600 dark:text-neutral-300">
                              {gap.affected_students_count} students affected
                            </span>
                            <Badge
                              variant="outline"
                              className="border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-400 text-xs"
                            >
                              {gap.percentage}% of cohort
                            </Badge>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          )}

          {/* TAB 2: PLACEMENT DRIVES */}
          {activeTab === "drives" && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-bold text-neutral-900 dark:text-neutral-50">
                    Campus Placement Drives
                  </h2>
                  <p className="text-xs sm:text-sm text-neutral-500">
                    Verified recruitment drives hosted directly on campus.
                  </p>
                </div>
                {canManageDrives && (
                  <Button
                    onClick={() => setShowNewDriveModal(true)}
                    size="sm"
                    className="flex items-center gap-1.5"
                  >
                    <PlusCircle className="w-4 h-4" />
                    Post Campus Drive
                  </Button>
                )}
              </div>

              {drives.length === 0 ? (
                <Card className="border-border p-8 text-center">
                  <Briefcase className="w-8 h-8 mx-auto text-muted-foreground mb-2" />
                  <p className="text-sm font-medium text-foreground">
                    No active campus placement drives scheduled
                  </p>
                  <p className="text-xs text-muted-foreground mt-1 max-w-sm mx-auto">
                    {canManageDrives
                      ? "Post an upcoming placement drive for eligible students in your college."
                      : "Your college Training & Placement Officer (TPO) has not published any drives yet."}
                  </p>
                </Card>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {drives.map((d) => (
                    <Card
                      key={d.id}
                      className="border-neutral-200 dark:border-neutral-800 hover:border-neutral-300 dark:hover:border-neutral-700 transition-all"
                    >
                      <CardContent className="p-5 flex flex-col justify-between h-full">
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <Badge variant="outline" className="text-xs capitalize mb-1">
                                {d.status}
                              </Badge>
                              <h3 className="text-base font-bold text-neutral-900 dark:text-neutral-50">
                                {d.role_title}
                              </h3>
                              <p className="text-sm font-medium text-indigo-600 dark:text-indigo-400">
                                {d.company_name}
                              </p>
                            </div>
                            {d.package_lpa && (
                              <div className="text-right">
                                <span className="text-xs text-neutral-500">Package</span>
                                <p className="text-sm font-bold text-emerald-600 dark:text-emerald-400">
                                  ₹{d.package_lpa} LPA
                                </p>
                              </div>
                            )}
                          </div>

                          {d.description && (
                            <p className="text-xs text-neutral-600 dark:text-neutral-400 mt-3 line-clamp-2">
                              {d.description}
                            </p>
                          )}

                          <div className="mt-4 pt-3 border-t border-neutral-100 dark:border-neutral-800 space-y-1.5 text-xs text-neutral-500">
                            <div className="flex items-center gap-1.5">
                              <Calendar className="w-3.5 h-3.5 text-neutral-400" />
                              <span>Drive Date: {d.drive_date}</span>
                            </div>
                            <div className="flex items-center gap-1.5">
                              <GraduationCap className="w-3.5 h-3.5 text-neutral-400" />
                              <span>
                                Eligible Courses:{" "}
                                {d.eligible_courses?.length ? d.eligible_courses.join(", ") : "All"}
                              </span>
                            </div>
                            <div className="flex items-center gap-1.5">
                              <TrendingUp className="w-3.5 h-3.5 text-neutral-400" />
                              <span>Minimum Readiness: {d.minimum_readiness_score}%</span>
                            </div>
                          </div>
                        </div>

                        <div className="mt-5 pt-3 border-t border-border flex items-center justify-between">
                          <span className="text-xs text-muted-foreground">
                            {d.applications_count ?? 0} student{(d.applications_count ?? 0) === 1 ? "" : "s"} applied
                          </span>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setActionError(null);
                              setApplyingDriveId(d.id);
                              setApplyNotes("");
                            }}
                            className="text-xs"
                          >
                            Apply for Drive
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* TAB 3: PLATFORM ADMIN METRICS */}
          {activeTab === "admin" && (
            <div className="space-y-6">
              <div>
                <h2 className="text-lg font-bold text-neutral-900 dark:text-neutral-50">
                  Platform Administrative Health
                </h2>
                <p className="text-xs sm:text-sm text-neutral-500">
                  Global operational and engagement metrics computed directly from database tables.
                </p>
              </div>

              {adminMetrics ? (
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Total Users</span>
                        <Users className="w-4 h-4 text-blue-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_registered_users}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Student Profiles</span>
                        <GraduationCap className="w-4 h-4 text-indigo-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_student_profiles}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Resumes Generated</span>
                        <FileText className="w-4 h-4 text-emerald-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_resumes_generated}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Mock Interviews</span>
                        <Bot className="w-4 h-4 text-violet-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_mock_interviews}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">DSA Submissions</span>
                        <Code2 className="w-4 h-4 text-amber-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_dsa_submissions}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Verified Jobs</span>
                        <Briefcase className="w-4 h-4 text-cyan-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_verified_jobs}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Job Applications</span>
                        <ArrowUpRight className="w-4 h-4 text-rose-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_job_applications}
                      </p>
                    </CardContent>
                  </Card>

                  <Card className="border-neutral-200 dark:border-neutral-800">
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <span className="text-xs text-neutral-500">Placement Drives</span>
                        <Building2 className="w-4 h-4 text-teal-500" />
                      </div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-neutral-50 mt-2">
                        {adminMetrics.total_placement_drives}
                      </p>
                    </CardContent>
                  </Card>
                </div>
              ) : (
                <div className="p-8 text-center text-sm text-neutral-500">
                  Admin metrics unavailable or not authorized.
                </div>
              )}

              {/* Admin TPO Provisioning Workflow */}
              <Card className="border-border">
                <CardHeader>
                  <CardTitle className="text-base font-semibold">
                    Provision College TPO Account
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <p className="text-xs text-muted-foreground">
                    Assign the Training &amp; Placement Officer role to a registered user and bind them to a verified institution from the curated ReferenceCollege directory.
                  </p>
                  <form onSubmit={handleProvisionTpo} className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
                    <div>
                      <label htmlFor="tpo-email-input" className="block text-xs font-medium mb-1">
                        Registered User Email
                      </label>
                      <input
                        id="tpo-email-input"
                        type="email"
                        required
                        value={tpoEmail}
                        onChange={(e) => setTpoEmail(e.target.value)}
                        placeholder="placement@college.edu"
                        className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                      />
                    </div>
                    <div>
                      <label htmlFor="tpo-college-select" className="block text-xs font-medium mb-1">
                        Verified College
                      </label>
                      <select
                        id="tpo-college-select"
                        required
                        value={tpoCollegeId}
                        onChange={(e) => setTpoCollegeId(e.target.value)}
                        className="w-full text-xs p-2.5 rounded-lg border border-input bg-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
                      >
                        {verifiedColleges.length === 0 ? (
                          <option value="">No curated colleges available</option>
                        ) : (
                          verifiedColleges.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.name} ({c.city})
                            </option>
                          ))
                        )}
                      </select>
                    </div>
                    <div className="flex items-center gap-3">
                      <label className="flex items-center gap-2 text-xs cursor-pointer">
                        <input
                          type="checkbox"
                          checked={tpoVerifyEmail}
                          onChange={(e) => setTpoVerifyEmail(e.target.checked)}
                          className="h-4 w-4 rounded border-input text-primary focus-visible:ring-2 focus-visible:ring-primary"
                        />
                        <span>Mark email verified</span>
                      </label>
                      <Button
                        type="submit"
                        size="sm"
                        isLoading={provisioningTpo}
                        disabled={!tpoEmail.trim() || !tpoCollegeId}
                      >
                        Assign TPO
                      </Button>
                    </div>
                  </form>

                  {provisionedTpos.length > 0 && (
                    <div className="pt-3 border-t border-border space-y-2">
                      <p className="text-xs font-semibold text-foreground">
                        Provisioned Placement Officers ({provisionedTpos.length})
                      </p>
                      <ul className="space-y-1.5 text-xs">
                        {provisionedTpos.map((tpo) => (
                          <li
                            key={tpo.id}
                            className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-muted/50 px-3 py-2"
                          >
                            <span className="font-medium text-foreground">{tpo.email}</span>
                            <span className="text-muted-foreground">
                              {tpo.college_name || "Unassigned College"}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          )}
        </>
      )}

      {/* MODAL: APPLY FOR DRIVE */}
      {applyingDriveId && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-neutral-200 dark:border-neutral-800 max-w-md w-full p-6 shadow-xl">
            <h3 className="text-lg font-bold text-neutral-900 dark:text-neutral-50">
              Apply for Campus Drive
            </h3>
            <p className="text-xs text-neutral-500 mt-1">
              Your verified readiness score and active resume will be shared with the recruiting team.
            </p>

            {applySuccessMsg ? (
              <div className="my-6 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-700 dark:text-emerald-400 text-xs flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                <span>{applySuccessMsg}</span>
              </div>
            ) : (
              <form onSubmit={handleApplyDrive} className="mt-4 space-y-4">
                <div>
                  <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                    Candidate Note (Optional)
                  </label>
                  <textarea
                    rows={3}
                    value={applyNotes}
                    onChange={(e) => setApplyNotes(e.target.value)}
                    placeholder="Briefly state your primary skill highlights or project links..."
                    className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  />
                </div>

                <div className="flex items-center justify-end gap-2 pt-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setApplyingDriveId(null)}
                    disabled={applySubmitting}
                    className="text-xs"
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    disabled={applySubmitting}
                    className="text-xs bg-indigo-600 hover:bg-indigo-700 text-white"
                  >
                    {applySubmitting ? "Submitting..." : "Confirm Application"}
                  </Button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* MODAL: CREATE PLACEMENT DRIVE */}
      {showNewDriveModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-neutral-900 rounded-2xl border border-neutral-200 dark:border-neutral-800 max-w-lg w-full p-6 shadow-xl">
            <h3 className="text-lg font-bold text-neutral-900 dark:text-neutral-50">
              Schedule New Campus Placement Drive
            </h3>
            <p className="text-xs text-neutral-500 mt-1">
              Create an official on-campus hiring drive for student cohorts.
            </p>

            <form onSubmit={handleCreateDrive} className="mt-4 space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                    Company Name *
                  </label>
                  <input
                    type="text"
                    required
                    value={newCompany}
                    onChange={(e) => setNewCompany(e.target.value)}
                    placeholder="e.g. Infosys, TCS, Wipro"
                    className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                    Role Title *
                  </label>
                  <input
                    type="text"
                    required
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value)}
                    placeholder="e.g. Graduate Software Engineer"
                    className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                    Drive Date *
                  </label>
                  <input
                    type="date"
                    required
                    value={newDate}
                    onChange={(e) => setNewDate(e.target.value)}
                    className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                    Package (LPA)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    value={newPackage}
                    onChange={(e) => setNewPackage(e.target.value)}
                    placeholder="e.g. 6.5"
                    className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                    Min Readiness (%)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={newMinReadiness}
                    onChange={(e) => setNewMinReadiness(e.target.value)}
                    className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                  Eligible Courses (comma-separated)
                </label>
                <input
                  type="text"
                  value={newCourses}
                  onChange={(e) => setNewCourses(e.target.value)}
                  placeholder="BCA, BSc CS, BTech, MCA"
                  className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-neutral-700 dark:text-neutral-300 mb-1">
                  Description
                </label>
                <textarea
                  rows={2}
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  placeholder="Drive schedule, round details, bond information..."
                  className="w-full text-xs p-2.5 rounded-lg border border-neutral-300 dark:border-neutral-700 bg-white dark:bg-neutral-800"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-3">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setShowNewDriveModal(false)}
                  disabled={creatingDrive}
                  className="text-xs"
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  disabled={creatingDrive}
                  className="text-xs bg-indigo-600 hover:bg-indigo-700 text-white"
                >
                  {creatingDrive ? "Creating..." : "Publish Drive"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
