"use client";

import * as React from "react";

import { Button, type ButtonProps } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface IconButtonProps extends Omit<ButtonProps, "size" | "children"> {
  label: string;
  children: React.ReactNode;
}

export function IconButton({
  label,
  className,
  children,
  variant = "ghost",
  ...props
}: IconButtonProps) {
  return (
    <Button
      type="button"
      size="icon"
      variant={variant}
      aria-label={label}
      title={label}
      className={cn(className)}
      {...props}
    >
      {children}
    </Button>
  );
}
