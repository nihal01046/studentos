import { ApiError, ApiResponse } from "./types";

let csrfTokenCache: string | null = null;

export function clearCsrfTokenCache(): void {
  csrfTokenCache = null;
}

export async function getCsrfToken(forceRefresh = false): Promise<string> {
  if (csrfTokenCache && !forceRefresh) return csrfTokenCache;
  try {
    const res = await fetch("/api/v1/auth/csrf/", {
      cache: "no-store",
      credentials: "same-origin",
    });
    if (res.ok) {
      const json: ApiResponse<{ csrfToken: string }> = await res.json();
      csrfTokenCache = json.data.csrfToken;
      return csrfTokenCache;
    }
  } catch (err) {
    console.error("Failed to fetch CSRF token", err);
  }
  return "";
}

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const isMutation = !["GET", "HEAD", "OPTIONS"].includes(method);
  const url = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;

  const executeRequest = async (forceRefreshCsrf = false) => {
    const headers = new Headers(options.headers || {});
    headers.set("Accept", "application/json");

    if (isMutation) {
      if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
        headers.set("Content-Type", "application/json");
      }
      const token = await getCsrfToken(forceRefreshCsrf);
      if (token) {
        headers.set("X-CSRFToken", token);
      }
    }

    return fetch(url, {
      ...options,
      headers,
      credentials: "same-origin",
    });
  };

  let res = await executeRequest(false);

  // Retry once with a fresh CSRF token if Django rotated the token (e.g. session change)
  if (res.status === 403 && isMutation) {
    res = await executeRequest(true);
  }

  // Clear cached CSRF token after auth state changes
  if (
    isMutation &&
    (url.includes("/auth/login") ||
      url.includes("/auth/logout") ||
      url.includes("/auth/register") ||
      url.includes("/auth/account"))
  ) {
    csrfTokenCache = null;
  }

  if (res.status === 204) {
    return undefined as unknown as T;
  }

  const body = await res.json().catch(() => ({
    success: false,
    error: {
      code: "PARSE_ERROR",
      message: "Unable to parse server response.",
      details: {},
    },
  }));

  if (!res.ok || body.success === false) {
    const errorPayload = body as ApiError;
    throw errorPayload;
  }

  return (body as ApiResponse<T>).data;
}
