"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAVIGATION_ITEMS, NavItem } from "@/lib/constants";
import { PhaseBadge } from "./PhaseBadge";
import { LayoutDashboard, Target, Compass, User, MoreHorizontal, X, Info } from "lucide-react";

export function MobileNav() {
  const pathname = usePathname();
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [selectedPhaseItem, setSelectedPhaseItem] = useState<NavItem | null>(null);

  // Essential primary mobile tabs
  const primaryTabs = [
    { title: "Home", href: "/dashboard", icon: LayoutDashboard },
    { title: "Skills", href: "/skills", icon: Target, isPhase: true, phase: 2 },
    { title: "Roadmap", href: "/roadmap", icon: Compass, isPhase: true, phase: 3 },
    { title: "Profile", href: "/profile", icon: User },
  ];

  return (
    <>
      <nav
        aria-label="Mobile Navigation"
        className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-card border-t border-border px-2 py-1.5 flex items-center justify-around"
      >
        {primaryTabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = pathname === tab.href;

          if (tab.isPhase) {
            const item = NAVIGATION_ITEMS.find((n) => n.href === tab.href);
            return (
              <button
                key={tab.href}
                type="button"
                onClick={() => setSelectedPhaseItem(item || null)}
                className="flex flex-col items-center justify-center p-1.5 rounded-lg text-muted-foreground hover:text-foreground text-[10px] font-medium"
              >
                <Icon className="w-5 h-5 mb-0.5 opacity-70" />
                <span>{tab.title}</span>
              </button>
            );
          }

          return (
            <Link
              key={tab.href}
              href={tab.href}
              className={`flex flex-col items-center justify-center p-1.5 rounded-lg text-[10px] font-medium transition-colors ${
                isActive ? "text-primary font-semibold" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <Icon className="w-5 h-5 mb-0.5" />
              <span>{tab.title}</span>
            </Link>
          );
        })}

        <button
          type="button"
          onClick={() => setIsMenuOpen(true)}
          className="flex flex-col items-center justify-center p-1.5 rounded-lg text-muted-foreground hover:text-foreground text-[10px] font-medium"
        >
          <MoreHorizontal className="w-5 h-5 mb-0.5" />
          <span>More</span>
        </button>
      </nav>

      {/* Full mobile menu drawer */}
      {isMenuOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm md:hidden flex flex-col justify-end"
        >
          <div className="bg-card text-card-foreground rounded-t-2xl border-t border-border p-6 max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 mb-4 border-b border-border">
              <h3 className="font-semibold text-base">All Features</h3>
              <button
                onClick={() => setIsMenuOpen(false)}
                className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground"
                aria-label="Close menu"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-1">
              {NAVIGATION_ITEMS.map((item) => {
                const Icon = item.icon;
                if (item.isBuilt) {
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setIsMenuOpen(false)}
                      className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium hover:bg-muted"
                    >
                      <Icon className="w-4 h-4" />
                      <span>{item.title}</span>
                    </Link>
                  );
                }
                return (
                  <button
                    key={item.href}
                    type="button"
                    onClick={() => {
                      setIsMenuOpen(false);
                      setSelectedPhaseItem(item);
                    }}
                    className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm text-muted-foreground hover:bg-muted"
                  >
                    <div className="flex items-center gap-3">
                      <Icon className="w-4 h-4 opacity-70" />
                      <span>{item.title}</span>
                    </div>
                    <PhaseBadge phase={item.phase} />
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Phase Modal */}
      {selectedPhaseItem && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
        >
          <div className="bg-card text-card-foreground rounded-xl border border-border max-w-sm w-full p-5 shadow-xl">
            <div className="flex items-start gap-3">
              <div className="p-2 rounded-lg bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                <Info className="w-5 h-5" />
              </div>
              <div className="space-y-2 flex-1">
                <div className="flex items-center justify-between">
                  <h4 className="font-semibold text-sm">{selectedPhaseItem.title}</h4>
                  <PhaseBadge phase={selectedPhaseItem.phase} />
                </div>
                <p className="text-xs text-muted-foreground">{selectedPhaseItem.description}</p>
                <p className="text-[11px] text-muted-foreground pt-2 border-t border-border">
                  Arrives in Phase {selectedPhaseItem.phase}. Real, deterministic calculations only.
                </p>
                <button
                  type="button"
                  onClick={() => setSelectedPhaseItem(null)}
                  className="mt-2 w-full py-2 bg-muted text-foreground text-xs font-medium rounded-lg"
                >
                  Understood
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
