import axios, { AxiosError, AxiosRequestConfig } from "axios";
import { getAccessToken } from "../../features/auth/hooks/auth.storage";

export const apiClient = axios.create({
  baseURL: "http://127.0.0.1:8000",
});

/**
 * Retourne une config axios avec le token Bearer.
 * À utiliser pour les endpoints protégés.
 */
export function getAuthConfig(
  extra?: AxiosRequestConfig
): AxiosRequestConfig {
  const token = getAccessToken();

  if (!token) {
    throw new Error("Utilisateur non authentifié.");
  }

  return {
    ...extra,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(extra?.headers ?? {}),
    },
  };
}

/**
 * Extrait un message d'erreur lisible depuis une erreur axios/FastAPI.
 */
export function extractApiError(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data;

    if (
      data &&
      typeof data === "object" &&
      "detail" in data &&
      typeof (data as { detail?: unknown }).detail === "string"
    ) {
      return (data as { detail: string }).detail;
    }

    if (
      data &&
      typeof data === "object" &&
      "message" in data &&
      typeof (data as { message?: unknown }).message === "string"
    ) {
      return (data as { message: string }).message;
    }
  }

  return fallback;
}

/**
 * Helper générique pour extraire des ids fréquents depuis une réponse API.
 */
export function extractIds(data: unknown): {
  courseId?: number;
  versionId?: number;
  sourceId?: number;
} {
  if (typeof data !== "object" || data === null) {
    return {};
  }

  const record = data as Record<string, unknown>;

  return {
    courseId:
      typeof record.course_id === "number"
        ? record.course_id
        : typeof record.id === "number"
        ? record.id
        : undefined,
    versionId:
      typeof record.version_id === "number" ? record.version_id : undefined,
    sourceId:
      typeof record.source_id === "number" ? record.source_id : undefined,
  };
}