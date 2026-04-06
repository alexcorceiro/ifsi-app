import type { AuthUser, SidebarMenuItem, SiderbarSection, UserRole } from "../types/siderbar.types";

export const ROLE_HIERARCHY: Record<UserRole, number> = {
  etudiant: 1,
  professeur: 2,
  gestionnaire: 3,
  administrateur: 4,
};

export function normalizeRole(role?: string): UserRole | null {
  if (!role) return null;

  const normalized = role.trim().toLowerCase();

  switch (normalized) {
    case "etudiant":
    case "étudiant":
      return "etudiant";
    case "professeur":
      return "professeur";
    case "gestionnaire":
      return "gestionnaire";
    case "administrateur":
    case "admin":
      return "administrateur";
    default:
      return null;
  }
}

export function getHighestRole(user?: AuthUser | null): UserRole {
  if (!user?.roles || user.roles.length === 0) {
    return "etudiant";
  }

  const normalizedRoles = user.roles
    .map(normalizeRole)
    .filter((role): role is UserRole => role !== null);

  if (normalizedRoles.length === 0) {
    return "etudiant";
  }

  return normalizedRoles.reduce((highest, current) => {
    return ROLE_HIERARCHY[current] > ROLE_HIERARCHY[highest] ? current : highest;
  }, normalizedRoles[0]);
}

export function hasRequiredRole(userRole: UserRole, requiredRole?: UserRole): boolean {
  if (!requiredRole) return true;
  return ROLE_HIERARCHY[userRole] >= ROLE_HIERARCHY[requiredRole];
}

export function hasRequiredPermission(
  userPermissions: string[] = [],
  requiredPermission?: string
): boolean {
  if (!requiredPermission) return true;
  return userPermissions.includes(requiredPermission);
}

export function canAccessMenuItem(
  item: SidebarMenuItem,
  userRole: UserRole,
  userPermissions: string[] = []
): boolean {
  const roleOk = hasRequiredRole(userRole, item.requiredRole);
  const permissionOk = hasRequiredPermission(userPermissions, item.requiredPermission);

  return roleOk && permissionOk;
}

export function filterSidebarSections(
  sections: SiderbarSection[],
  userRole: UserRole,
  userPermissions: string[] = []
): SiderbarSection[] {
  return sections
    .map((section) => {
      const filteredItems = section.items
        .filter((item) => canAccessMenuItem(item, userRole, userPermissions))
        .map((item) => {
          if (!item.children) return item;

          const filteredChildren = item.children.filter((child) =>
            canAccessMenuItem(child, userRole, userPermissions)
          );

          return {
            ...item,
            children: filteredChildren,
          };
        })
        .filter((item) => !item.children || item.children.length > 0);

      return {
        ...section,
        items: filteredItems,
      };
    })
    .filter((section) => section.items.length > 0);
}

