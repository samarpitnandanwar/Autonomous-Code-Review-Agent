import type { HTMLAttributes } from "react";

import { cn } from "@/lib/utils";
import { typography } from "@/lib/constants/design-tokens";

type TypographyVariant = keyof typeof typography;

export interface TypographyProps extends HTMLAttributes<HTMLElement> {
  variant?: TypographyVariant;
  as?: "h1" | "h2" | "h3" | "h4" | "p" | "span" | "label" | "code";
}

export function Typography({
  variant = "body",
  as,
  className,
  ...props
}: TypographyProps) {
  const Comp =
    as ??
    (variant === "pageTitle"
      ? "h1"
      : variant === "sectionTitle"
        ? "h2"
        : variant === "cardTitle"
          ? "h3"
          : variant === "code"
            ? "code"
            : variant === "label"
              ? "label"
              : "p");

  return <Comp className={cn(typography[variant], className)} {...props} />;
}
