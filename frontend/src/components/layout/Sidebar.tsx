"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAVIGATION_ITEMS, NavItem } from "@/lib/constants";
import { PhaseBadge } from "./PhaseBadge";
import { Sparkles, X, Info } from "lucide-react";

export function Sidebar() {
  const pathname = usePathname();
  const [selectedPhaseItem, setSelectedPhaseItem] = useState<NavItem | null>(null);

  return (
    <>
      <aside
        className="hidden md:flex flex-col w-64 border-r border-border bg-card text-card-foreground shrink-0 h-screen sticky top-0"
        aria-label="Main Navigation"
      >
        {/* Brand */}
        <div className="flex items-center gap-2.5 px-6 h-16 border-b border-border">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center text-primary-foreground shadow-sm">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <span className="font-bold text-lg tracking-tight">StudentOS</span>
            <span className="text-[10px] block text-muted-foreground uppercase tracking-widest font-semibold">
              Career OS
            </span>
          </div>
        </div>

        {/* Navigation list */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAVIGATION_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href;

            if (item.isBuilt) {
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-primary/10 text-primary font-semibold"
                      : "text-muted-foreground hover:text-foreground hover:bg-muted"
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span className="flex-1 truncate">{item.title}</span>
                </Link>
              );
            }

            // Unbuilt Phase Item: Clicking triggers informative modal
            return (
              <button
                key={item.href}
                type="button"
                onClick={() => setSelectedPhaseItem(item)}
                className="w-full flex items-center justify-between gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-muted-foreground hover:text-foreground hover:bg-muted transition-colors text-left group"
              >
                <div className="flex items-center gap-3 truncate">
                  <Icon className="w-4 h-4 shrink-0 opacity-70 group-hover:opacity-100" />
                  <span className="truncate">{item.title}</span>
                </div>
                <PhaseBadge phase={item.phase} />
              </button>
            );
          })}
        </nav>

        {/* Footer info */}
        <div className="p-4 border-t border-border">
          <div className="text-xs text-muted-foreground space-y-1">
            <p className="font-medium text-foreground">Deterministic Career OS</p>
            <p className="text-[11px] leading-relaxed">
              Real data only. Deterministic calculations.
            </p>
          </div>
        </div>
      </aside>

      {/* Unbuilt Phase Modal */}
      {selectedPhaseItem && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="phase-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
          onKeyDown={(e) => e.key === "Escape" && setSelectedPhaseItem(null)}
        >
          <div className="bg-card text-card-foreground rounded-xl border border-border max-w-md w-full p-6 shadow-xl relative animate-in fade-in zoom-in-95 duration-150">
            <button
              onClick={() => setSelectedPhaseItem(null)}
              className="absolute top-4 right-4 p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted"
              aria-label="Close dialog"
            >
              <X className="w-4 h-4" />
            </button>
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                <Info className="w-5 h-5" />
              </div>
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <h3 id="phase-modal-title" className="font-semibold text-base">
                    {selectedPhaseItem.title}
                  </h3>
                  <PhaseBadge phase={selectedPhaseItem.phase} />
                </div>
                <p className="text-sm text-muted-foreground">
                  {selectedPhaseItem.description}
                </p>
                <div className="pt-3 border-t border-border text-xs text-muted-foreground">
                  Scheduled for release in Phase {selectedPhaseItem.phase}. This control is intentionally disabled to avoid placeholder or fabricated data.
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
