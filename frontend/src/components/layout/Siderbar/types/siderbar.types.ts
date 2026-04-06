import type { LucideIcon } from "lucide-react";

export type UserRole =
  | "etudiant"
  | "professeur"
  | "gestionnaire"
  | "administrateur";

export interface SidebarMenuItem {
  label: string;
  to: string;
  icon?: LucideIcon;
  exact?: boolean;
  children?: SidebarMenuItem[];
  requiredRole?: UserRole;
  requiredPermission?: string;
}

export interface SiderbarSection {
    title?: string;
    items: SidebarMenuItem[];
}

export interface AuthUser {
    id: number | string;
    first_name?: string;
    last_name?: string;
    email: string;
    roles?: string[];
    permissions?: string[];
}

export interface AuthRoleObject {
  name: string;
}

export type RawRole = string | AuthRoleObject;

export interface AuthMeUser {
  id: number | string;
  first_name?: string;
  last_name?: string;
  email: string;
}

export interface SidebarUser {
  id: number | string;
  first_name?: string;
  last_name?: string;
  email: string;
  roles: string[];
  permissions: string[];
}