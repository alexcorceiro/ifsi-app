export type AuthRole = {
  id: number;
  label: string;
  description?: string | null;
};

export type AuthUser = {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  pseudo: string | null;
  is_active: boolean;
};

export type AuthTokens = {
  access_token: string;
  refresh_token: string;
};

export type LoginPayload = {
  email: string;
  password: string;
};

export type RegisterPayload = {
  first_name: string;
  last_name: string;
  email: string;
  password: string;
};

export type AuthMeResponse = {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  pseudo: string | null;
  is_active: boolean;
  created_at: string;
  roles: AuthRole[];
  permissions: string[];
};

export type LoginResponse = {
  user: AuthUser;
  tokens: AuthTokens;
};

export type RegisterResponse = {
  ok?: boolean;
  message?: string;
  user_id?: number;
};

export type LogoutResponse = {
  ok?: boolean;
  message?: string;
};