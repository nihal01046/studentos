import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import TodayPlan from "@/components/TodayPlan";

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-background text-foreground [--primary:#0067ff] dark:[--primary:#5ca0ff]">
      {/* Navbar */}
      <header className="h-16 border-b border-border/70 px-4 sm:px-6 flex items-center justify-between max-w-6xl mx-auto w-full gap-3">
        <Link
          href="/"
          className="inline-flex items-center shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0067ff] dark:focus-visible:ring-[#5ca0ff] rounded-lg"
        >
          <BrandLogo variant="wordmark" size="md" priority />
        </Link>
        <nav aria-label="Account navigation" className="flex items-center gap-3 sm:gap-5 shrink-0">
          <Link
            href="/login"
            className="text-sm font-medium whitespace-nowrap text-foreground hover:text-[#0067ff] dark:hover:text-[#5ca0ff] transition-colors rounded px-1 py-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0067ff] dark:focus-visible:ring-[#5ca0ff]"
          >
            Log in
          </Link>
          <Link
            href="/register"
            className="text-sm font-medium whitespace-nowrap px-3.5 sm:px-4 py-2 rounded-lg bg-[#0067ff] text-white hover:bg-[#005ce6] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0067ff] focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          >
            Get started
          </Link>
        </nav>
      </header>

      {/* Two-column hero on desktop, stacked on mobile */}
      <main className="flex-1 w-full max-w-6xl mx-auto px-4 sm:px-6 py-10 sm:py-16 lg:py-20 flex items-center">
        <div className="w-full grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-14 items-center">
          {/* Left column: plain typography and primary CTA */}
          <div className="lg:col-span-6 space-y-6">
            <h1 className="text-3xl sm:text-5xl font-bold tracking-tight leading-[1.12] text-foreground">
              Not sure what to do next for placements?
            </h1>

            <p className="text-base sm:text-lg text-muted-foreground leading-relaxed max-w-lg">
              Tell us your target role and how much time you have. Get three things to do today.
            </p>

            <div className="pt-1">
              <Link
                href="/register"
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 rounded-lg bg-[#0067ff] text-white font-medium hover:bg-[#005ce6] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0067ff] focus-visible:ring-offset-2 focus-visible:ring-offset-background"
              >
                Create free account
                <ArrowRight className="w-4 h-4" aria-hidden="true" />
              </Link>
            </div>
          </div>

          {/* Right column: TodayPlan example component */}
          <div className="lg:col-span-6 flex justify-center lg:justify-end">
            <TodayPlan />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-border/70 py-6 px-4 sm:px-6 text-center text-xs text-muted-foreground">
        <p>Built for students. Grounded in reality.</p>
      </footer>
    </div>
  );
}
