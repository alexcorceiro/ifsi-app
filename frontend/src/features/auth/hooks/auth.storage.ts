import type { LoginResponse } from "../schemas/auth.schema";

const ACCESS_TOKEN_KEY = "access_token";
const REFRESH_TOKEN_KEY = "refresh_token";
const REMEMBER_DEVICE_KEY = "remember_device";

function getPreferredStorage(rememberDevice: boolean): Storage {
  return rememberDevice ? localStorage : sessionStorage;
}

export function saveAuthSession(data: LoginResponse, rememberDevice: boolean) {
  const storage = getPreferredStorage(rememberDevice);

  clearAuthSession();

  if (!data?.tokens?.access_token) {
    throw new Error("Access token manquant dans la réponse de login.");
  }

  storage.setItem(ACCESS_TOKEN_KEY, data.tokens.access_token);

  if (data?.tokens?.refresh_token) {
    storage.setItem(REFRESH_TOKEN_KEY, data.tokens.refresh_token);
  }

  if (rememberDevice) {
    localStorage.setItem(REMEMBER_DEVICE_KEY, "true");
  } else {
    localStorage.removeItem(REMEMBER_DEVICE_KEY);
  }

  console.log("[AUTH STORAGE] rememberDevice =", rememberDevice);
  console.log(
    "[AUTH STORAGE] access in session =",
    sessionStorage.getItem(ACCESS_TOKEN_KEY)
  );
  console.log(
    "[AUTH STORAGE] access in local =",
    localStorage.getItem(ACCESS_TOKEN_KEY)
  );
}

export function getAccessToken(): string | null {
  return (
    sessionStorage.getItem(ACCESS_TOKEN_KEY) ||
    localStorage.getItem(ACCESS_TOKEN_KEY)
  );
}

export function getRefreshToken(): string | null {
  return (
    sessionStorage.getItem(REFRESH_TOKEN_KEY) ||
    localStorage.getItem(REFRESH_TOKEN_KEY)
  );
}

export function shouldRememberDevice(): boolean {
  return localStorage.getItem(REMEMBER_DEVICE_KEY) === "true";
}

export function clearAuthSession() {
  sessionStorage.removeItem(ACCESS_TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_TOKEN_KEY);

  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(REMEMBER_DEVICE_KEY);
}