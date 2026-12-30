"use client";

import React from "react";
import Link from "next/link";
import { useAuth } from "@/lib/session";
import { ThemeToggle } from "./ThemeToggle";
import { BrandLogo } from "./BrandLogo";
import { LogOut, UserCircle } from "lucide-react";

export function Topbar() {
  const { user, logout } = useAuth();

  return (
    <header className="h-16 border-b border-border bg-card/80 backdrop-blur-sm px-4 md:px-6 flex items-center justify-between sticky top-0 z-40">
      <div className="flex items-center gap-3 min-w-0">
        <Link
          href="/dashboard"
          className="md:hidden inline-flex items-center shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-lg"
        >
          <BrandLogo variant="wordmark" size="sm" priority />
        </Link>
        <h1 className="text-base font-semibold tracking-tight text-foreground hidden md:block">
          Student Career OS
        </h1>
      </div>

      <div className="flex items-center gap-3">
        <ThemeToggle />

        {user ? (
          <div className="flex items-center gap-3 pl-3 border-l border-border">
            <Link
              href="/profile"
              className="flex items-center gap-2 text-sm text-foreground hover:text-primary transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-lg p-1"
            >
              <UserCircle className="w-5 h-5 text-muted-foreground" />
              <span className="font-medium max-w-[84px] sm:max-w-[120px] truncate">
                {user.first_name || user.email.split("@")[0]}
              </span>
            </Link>

            <button
              onClick={() => logout()}
              type="button"
              className="p-2 rounded-lg text-muted-foreground hover:text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500"
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <Link
              href="/login"
              className="text-sm font-medium px-3 py-1.5 rounded-lg hover:bg-muted text-foreground transition-colors"
            >
              Log in
            </Link>
            <Link
              href="/register"
              className="text-sm font-medium px-3 py-1.5 rounded-lg bg-primary text-primary-foreground hover:bg-primary-600 transition-colors"
            >
              Sign up
            </Link>
          </div>
        )}
      </div>
    </header>
  );
}
