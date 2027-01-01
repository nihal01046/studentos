import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { BrandLogo } from "@/components/layout/BrandLogo";

const EXAMPLE_TASKS = [
  {
    minutes: 25,
    title: "Finish the array and DOM event loop practice set",
    reason:
      "Campus drives ask basic JavaScript output questions in round 1 before anyone checks your React projects.",
  },
  {
    minutes: 20,
    title: "Fix keyboard navigation and contrast on your portfolio site",
    reason:
      "Clean up your live demo link now before next week's semester exams pause your project work.",
  },
  {
    minutes: 15,
    title: "Write two specific bullets for your main project on your resume",
    reason:
      "Most placement forms ask for a one-page PDF on short notice when shortlists open.",
  },
] as const;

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

          {/* Right column: large example daily plan */}
          <section
            aria-labelledby="example-plan-heading"
            className="lg:col-span-6 rounded-2xl border border-border/70 bg-card p-5 sm:p-8"
          >
            <div className="flex flex-wrap items-baseline justify-between gap-2 pb-4 border-b border-border/70">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#0067ff] dark:text-[#5ca0ff]">
                Example daily plan
              </p>
              <p className="text-xs font-medium text-muted-foreground">
                Target: Frontend Developer · 60 min total
              </p>
            </div>

            <h2
              id="example-plan-heading"
              className="mt-5 text-xl sm:text-2xl font-bold tracking-tight leading-snug text-card-foreground"
            >
              You have 60 minutes. Do these three things.
            </h2>

            <ol className="mt-6 divide-y divide-border/70">
              {EXAMPLE_TASKS.map((task) => (
                <li
                  key={task.title}
                  className="py-4 first:pt-0 last:pb-0 flex items-start gap-4"
                >
                  <span className="w-14 shrink-0 pt-0.5 text-sm font-semibold tabular-nums text-[#0067ff] dark:text-[#5ca0ff]">
                    {task.minutes} min
                  </span>
                  <div className="min-w-0">
                    <h3 className="text-base font-semibold leading-snug text-card-foreground">
                      {task.title}
                    </h3>
                    <p className="mt-1 text-sm text-muted-foreground leading-relaxed">
                      {task.reason}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </section>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-border/70 py-6 px-4 sm:px-6 text-center text-xs text-muted-foreground">
        <p>Built for students. Grounded in reality.</p>
      </footer>
    </div>
  );
}
