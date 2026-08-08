"use client";

import { useCallback } from "react";

import { authService } from "@/services/auth";
import { useAuthStore } from "@/store/auth-store";
import type { LoginInput, RegisterInput } from "@/types/auth";

export function useAuth() {
  const user = useAuthStore((state) => state.user);
  const accessToken = useAuthStore((state) => state.accessToken);
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const isLoading = useAuthStore((state) => state.isLoading);
  const isInitialized = useAuthStore((state) => state.isInitialized);

  const login = useCallback(async (input: LoginInput) => {
    return authService.login(input);
  }, []);

  const register = useCallback(async (input: RegisterInput) => {
    return authService.register(input);
  }, []);

  const logout = useCallback(async () => {
    await authService.logout();
  }, []);

  const logoutAll = useCallback(async () => {
    const token = useAuthStore.getState().accessToken;
    if (!token) {
      useAuthStore.getState().clearSession();
      return;
    }
    await authService.logoutAll(token);
  }, []);

  return {
    user,
    accessToken,
    isAuthenticated,
    isLoading,
    isInitialized,
    login,
    register,
    logout,
    logoutAll,
  };
}
