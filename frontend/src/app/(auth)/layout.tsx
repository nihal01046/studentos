import React from "react";
import Link from "next/link";
import { Sparkles } from "lucide-react";
import { ThemeToggle } from "@/components/layout/ThemeToggle";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col justify-between bg-muted/40 text-foreground p-4 sm:p-6">
      <header className="flex items-center justify-between max-w-5xl mx-auto w-full">
        <Link href="/" className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center text-primary-foreground font-bold">
            <Sparkles className="w-5 h-5" />
          </div>
          <span className="font-bold text-lg tracking-tight">StudentOS</span>
        </Link>
        <ThemeToggle />
      </header>

      <main className="w-full max-w-md mx-auto my-8">
        <div className="bg-card text-card-foreground p-6 sm:p-8 rounded-2xl border border-border shadow-sm">
          {children}
        </div>
      </main>

      <footer className="text-center text-xs text-muted-foreground pb-4">
        <p>No fake jobs. No invented scores. Built for Indian college students.</p>
      </footer>
    </div>
  );
}
