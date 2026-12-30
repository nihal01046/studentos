import Link from "next/link";
import { BrandLogo } from "@/components/layout/BrandLogo";

export default function PrivacyPolicyPage() {
  const supportEmail = process.env.NEXT_PUBLIC_SUPPORT_EMAIL || "privacy@studentos.local";

  return (
    <main className="min-h-screen bg-background text-foreground py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-3xl mx-auto space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border pb-6">
          <div className="space-y-2">
            <Link
              href="/"
              className="inline-flex items-center mb-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-lg"
            >
              <BrandLogo variant="wordmark" size="sm" priority />
            </Link>
            <p className="text-xs font-semibold uppercase tracking-wider text-primary">
              DPDP Privacy Notice
            </p>
            <h1 className="text-3xl font-bold tracking-tight mt-1">
              GO StudentOS Privacy Policy
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              Transparent disclosure of how student career, academic, and connected account data is processed.
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs font-medium">
            <Link href="/settings" className="text-primary hover:underline">
              Settings
            </Link>
            <Link href="/" className="text-muted-foreground hover:text-foreground">
              Home
            </Link>
          </div>
        </div>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">1. Who We Are</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            GO StudentOS is a deterministic career operating system built for college students. For data access,
            correction, or grievance requests, contact <span className="font-medium text-foreground">{supportEmail}</span>.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">2. What Data We Collect</h2>
          <ul className="list-disc pl-5 text-sm text-muted-foreground space-y-1.5">
            <li><strong>Account &amp; Profile:</strong> Email, name, college affiliation, degree/course, graduation year, and study preferences.</li>
            <li><strong>Skills, Roadmap &amp; Academics:</strong> Declared/verified skills, study-note progress, subjects, assignments, and exam schedules.</li>
            <li><strong>Resumes, Interviews &amp; Analytics:</strong> Saved resume drafts, mock interview responses, DSA submissions, and daily study logs.</li>
            <li><strong>Connected Accounts (Opt-In):</strong>
              <ul className="list-disc pl-5 mt-1 space-y-1">
                <li>GitHub: public username, avatar link, public repository count, and repository languages.</li>
                <li>LinkedIn: OpenID Connect ID, full name, email address, and profile picture link.</li>
                <li>One-time OAuth tokens are never stored in the GO StudentOS database.</li>
              </ul>
            </li>
          </ul>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">3. Purpose &amp; Deterministic Processing</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            Data is used solely to compute explainable readiness scores, target skill gaps, career study roadmaps,
            ATS checks, and campus placement drive matching scoped to your selected institution. No fake metrics
            are generated when inputs are absent.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">4. Retention, Backups &amp; Deletion</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            Your records are retained while your account remains active or until you disconnect external accounts
            or delete your account in Settings. Account deletion immediately anonymizes PII, deletes linked social
            profiles, revokes all active sessions, and records consent withdrawal timestamps for DPDP compliance.
            Encrypted hosting backups, where enabled, follow the configured backup retention lifecycle.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">5. Your Rights Under DPDP</h2>
          <ul className="list-disc pl-5 text-sm text-muted-foreground space-y-1.5">
            <li>Download a machine-readable JSON copy of all your records anytime in Settings.</li>
            <li>Correct profile details or withdraw OAuth consent with one click in Settings.</li>
            <li>Connect external OAuth accounts only if you confirm you are aged 18 or over.</li>
            <li>Escalate unresolved privacy complaints to the Data Protection Board of India.</li>
          </ul>
        </section>
      </div>
    </main>
  );
}
