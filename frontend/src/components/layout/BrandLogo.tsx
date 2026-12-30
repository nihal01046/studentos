import React from "react";

type BrandLogoVariant = "wordmark" | "mark" | "app-icon";
type BrandLogoSize = "sm" | "md" | "lg";

interface BrandLogoProps {
  variant?: BrandLogoVariant;
  size?: BrandLogoSize;
  className?: string;
  priority?: boolean;
}

const WORDMARK_HEIGHT_CLASSES: Record<BrandLogoSize, string> = {
  sm: "h-6 w-auto",
  md: "h-8 w-auto",
  lg: "h-9 w-auto",
};

const ICON_SIZE_CLASSES: Record<BrandLogoSize, string> = {
  sm: "h-6 w-6",
  md: "h-8 w-8",
  lg: "h-10 w-10",
};

export function BrandLogo({
  variant = "wordmark",
  size = "md",
  className = "",
  priority = false,
}: BrandLogoProps) {
  const loadingMode = priority ? "eager" : "lazy";

  if (variant === "app-icon") {
    return (
      <img
        src="/logos/logo-app-icon.png"
        alt="GO StudentOS"
        width={512}
        height={512}
        loading={loadingMode}
        decoding="async"
        className={`${ICON_SIZE_CLASSES[size]} rounded-lg object-contain shrink-0 ${className}`.trim()}
      />
    );
  }

  if (variant === "mark") {
    return (
      <>
        <img
          src="/logos/logo-mark.png"
          alt="GO StudentOS"
          width={512}
          height={512}
          loading={loadingMode}
          decoding="async"
          className={`block dark:hidden ${ICON_SIZE_CLASSES[size]} object-contain shrink-0 ${className}`.trim()}
        />
        <img
          src="/logos/logo-app-icon.png"
          alt="GO StudentOS"
          width={512}
          height={512}
          loading={loadingMode}
          decoding="async"
          className={`hidden dark:block ${ICON_SIZE_CLASSES[size]} rounded-lg object-contain shrink-0 ${className}`.trim()}
        />
      </>
    );
  }

  return (
    <>
      <img
        src="/logos/logo-wordmark-light.png"
        alt="GO StudentOS"
        width={1000}
        height={255}
        loading={loadingMode}
        decoding="async"
        className={`block dark:hidden ${WORDMARK_HEIGHT_CLASSES[size]} max-w-full object-contain shrink-0 ${className}`.trim()}
      />
      <img
        src="/logos/logo-wordmark-dark.png"
        alt="GO StudentOS"
        width={1000}
        height={255}
        loading={loadingMode}
        decoding="async"
        className={`hidden dark:block ${WORDMARK_HEIGHT_CLASSES[size]} max-w-full object-contain shrink-0 ${className}`.trim()}
      />
    </>
  );
}
