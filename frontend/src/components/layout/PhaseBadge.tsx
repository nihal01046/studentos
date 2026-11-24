import React from "react";

interface PhaseBadgeProps {
  phase: number;
}

export function PhaseBadge({ phase }: PhaseBadgeProps) {
  return (
    <span
      className="inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-medium bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300 border border-amber-300 dark:border-amber-800/60"
      title={`This capability is scheduled for Phase ${phase}`}
    >
      Phase {phase}
    </span>
  );
}
