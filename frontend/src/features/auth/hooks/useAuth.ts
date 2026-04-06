import { MeResponse } from "../schemas/auth.schema";

export function getRoleLabels(user: MeResponse | null): string[] {
  if (!user) return [];
  return user.roles.map((role) => role.label.toLowerCase());
}

export function hasRole(user: MeResponse | null, roleLabel: string): boolean {
  return getRoleLabels(user).includes(roleLabel.toLowerCase());
}

export function hasAnyRole(user: MeResponse | null, roleLabels: string[]): boolean {
  const labels = getRoleLabels(user);
  return roleLabels.some((role) => labels.includes(role.toLowerCase()));
}

export function hasPermission(user: MeResponse | null, permission: string): boolean {
  if (!user) return false;
  return user.permissions.includes(permission);
}

export function canAccess(
  user: MeResponse | null,
  options?: {
    roles?: string[];
    permissions?: string[];
  }
): boolean {
  if (!user || !user.is_active) return false;

  const isAdmin = hasRole(user, "Administrateur");

  if (isAdmin) return true;

  const requiredRoles = options?.roles ?? [];
  const requiredPermissions = options?.permissions ?? [];

  const roleOk =
    requiredRoles.length === 0 || hasAnyRole(user, requiredRoles);

  const permissionOk =
    requiredPermissions.length === 0 ||
    requiredPermissions.some((perm) => hasPermission(user, perm));

  return roleOk && permissionOk;
}