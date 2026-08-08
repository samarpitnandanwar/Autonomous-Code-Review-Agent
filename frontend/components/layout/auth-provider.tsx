"use client";

import { useEffect, type ReactNode } from "react";

import { authService } from "@/services/auth";
import { useAuthStore } from "@/store/auth-store";

export function AuthProvider({ children }: { children: ReactNode }) {
  const isInitialized = useAuthStore((state) => state.isInitialized);

  useEffect(() => {
    if (!isInitialized) {
      void authService.bootstrap();
    }
  }, [isInitialized]);

  return children;
}
