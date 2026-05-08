import { apiClient } from "../../../shared/api/client";
import type { LoginPayload, LoginResponse, LogoutResponse, RegisterPayload, RegisterResponse, AuthMeResponse } from "../schemas/auth.schema";
import { getAccessToken, getRefreshToken } from "../hooks/auth.storage";

export async function loginUser(payload: LoginPayload){
    const response = await apiClient.post("/api/auth/login", payload);
    return response.data
}

export async function registerUser(payload:RegisterPayload) {
    const response = await apiClient.post("/api/auth/ergister", payload)
    return response.data
}


export async function fetchMe(): Promise<AuthMeResponse> {
  const accessToken = getAccessToken();

  if (!accessToken) {
    throw new Error("Aucun access token trouvé");
  }

  const response = await apiClient.get("/api/auth/me", {
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });

  return response.data;
}

export async function logoutUser(): Promise<LogoutResponse> {
  const accessToken = getAccessToken();
  const refreshToken = getRefreshToken();

  if (!accessToken) {
    throw new Error("Aucun access token trouvé");
  }

  const response = await apiClient.post(
    "/api/auth/logout",
    {
      refresh_token: refreshToken,
    },
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  return response.data;
}



export function saveCurrentUser(user: AuthMeResponse) {
  localStorage.setItem("user", JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  localStorage.removeItem("user");
  localStorage.removeItem("remember_device");
}