"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "./api";
import { User } from "./types";

export function useAuth() {
  const queryClient = useQueryClient();

  // Section E Bug 5: Never detect session from document.cookie (HttpOnly).
  // Query authoritative server endpoint /api/v1/auth/me/
  const { data: user, isLoading, isError, error } = useQuery<User>({
    queryKey: ["auth", "me"],
    queryFn: () => apiClient<User>("/api/v1/auth/me/"),
    retry: false,
  });

  const logoutMutation = useMutation({
    mutationFn: () => apiClient("/api/v1/auth/logout/", { method: "POST" }),
    onSuccess: () => {
      queryClient.setQueryData(["auth", "me"], null);
      queryClient.invalidateQueries();
      window.location.href = "/login";
    },
  });

  return {
    user: user || null,
    isAuthenticated: !!user,
    isLoading,
    isError,
    logout: logoutMutation.mutate,
  };
}
