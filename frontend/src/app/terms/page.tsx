import Link from "next/link";
import { BrandLogo } from "@/components/layout/BrandLogo";

export default function TermsOfServicePage() {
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
              Platform Terms
            </p>
            <h1 className="text-3xl font-bold tracking-tight mt-1">
              GO StudentOS Terms of Service
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              Rules governing student, Placement Officer (TPO), and institutional use of GO StudentOS.
            </p>
          </div>
          <div className="flex items-center gap-3 text-xs font-medium">
            <Link href="/privacy" className="text-primary hover:underline">
              Privacy Policy
            </Link>
            <Link href="/" className="text-muted-foreground hover:text-foreground">
              Home
            </Link>
          </div>
        </div>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">1. Honest Readiness &amp; Job Guidance</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            GO StudentOS provides deterministic skill-gap, ATS, and readiness analytics based strictly on your recorded
            inputs and verified institutional data. Readiness scores are educational indicators and do not guarantee
            employment or campus placement outcomes.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">2. Institutional &amp; Employer Listings</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            Campus placement drives published by authorized Training &amp; Placement Officers
            or platform administrators must accurately represent real opportunities, eligibility criteria, and
            compensation terms.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">3. Acceptable Use &amp; Code Execution</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            Users may not attempt to bypass authentication, access cross-college or cross-user records, or submit
            malicious payloads to practice coding sandboxes.
          </p>
        </section>

        <section className="space-y-2">
          <h2 className="text-lg font-semibold">4. Account Termination</h2>
          <p className="text-sm text-muted-foreground leading-relaxed">
            You may export your data or permanently delete your account at any time from{" "}
            <Link href="/settings" className="text-primary hover:underline">
              Settings
            </Link>
            .
          </p>
        </section>
      </div>
    </main>
  );
}
