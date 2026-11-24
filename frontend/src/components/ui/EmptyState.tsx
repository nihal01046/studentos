import React from "react";
import Link from "next/link";
import { Button } from "./Button";

interface EmptyStateProps {
  icon: any;
  title: string;
  description: string;
  actionText?: string;
  actionHref?: string;
  actionOnClick?: () => void;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionText,
  actionHref,
  actionOnClick,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center rounded-xl border border-dashed border-border bg-card/50">
      <div className="p-3.5 rounded-full bg-muted text-muted-foreground mb-4">
        <Icon className="w-6 h-6" />
      </div>
      <h4 className="text-base font-medium text-foreground mb-1">{title}</h4>
      <p className="text-sm text-muted-foreground max-w-sm mb-5">{description}</p>
      {actionText && actionHref && (
        <Link href={actionHref}>
          <Button size="sm">{actionText}</Button>
        </Link>
      )}
      {actionText && actionOnClick && (
        <Button size="sm" onClick={actionOnClick}>
          {actionText}
        </Button>
      )}
    </div>
  );
}
