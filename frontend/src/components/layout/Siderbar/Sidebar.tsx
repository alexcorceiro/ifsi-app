import { useEffect, useMemo, useState } from "react";
import { NavLink } from "react-router-dom";
import "./Sidebar.css";

import { fetchMe } from "../../../features/auth/api/auth.api";
import { filterSidebarSections, getHighestRole } from "./utils/siderbar.utils";
import type { AuthUser, UserRole, SidebarUser } from "./types/siderbar.types";
import { SIDERBAR_SECTIONS } from "./config/siderbar.config";
import type { AuthMeResponse } from "../../../features/auth/schemas/auth.schema";

// ✅ Emplacement du logo du projet
// Remplace le chemin par le vrai fichier de ton projet si besoin
import Logo from "../../../assets/logoSider.png";


function getUserDisplayName(user: AuthUser | null): string {
  if (!user) return "Utilisateur";

  const fullName = `${user.first_name ?? ""} ${user.last_name ?? ""}`.trim();
  if (fullName) return fullName;

  return user.email;
}

function mapMeToSidebarUser(me: AuthMeResponse): SidebarUser {
  return {
    id: me.id,
    first_name: me.first_name,
    last_name: me.last_name,
    email: me.email,
    roles: (me.roles ?? []).map((role: any) => {
      return role.name || role.label || role.code || role;
    }),
    permissions: me.permissions ?? [],
  };
}

function getRoleLabel(role: UserRole): string {
  switch (role) {
    case "etudiant":
      return "Étudiant";
    case "professeur":
      return "Professeur";
    case "gestionnaire":
      return "Gestionnaire";
    case "administrateur":
      return "Administrateur";
    default:
      return "Utilisateur";
  }
}

export default function Sidebar() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;

    async function loadUser() {
      try {
        const me: AuthMeResponse = await fetchMe();

        if (!isMounted) return;

        const normalizedUser = mapMeToSidebarUser(me);
        setUser(normalizedUser);
      } catch (error) {
        console.error("Erreur lors du chargement du profil utilisateur :", error);

        if (!isMounted) return;
        setUser(null);
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }

    loadUser();

    return () => {
      isMounted = false;
    };
  }, []);

  const highestRole: UserRole = useMemo(() => {
    return getHighestRole(user);
  }, [user]);

  const sidebarSections = useMemo(() => {
    return filterSidebarSections(
      SIDERBAR_SECTIONS,
      highestRole,
      user?.permissions ?? []
    );
  }, [highestRole, user?.permissions]);

  if (loading) {
    return (
      <aside className="sidebar">
        <div className="sidebar__header">
          <div className="sidebar__brand">
            <img
              src={Logo}
              alt="Logo IFSI App"
              className="sidebar__logo"
            />
            <span>IFSI App</span>
          </div>
          <div className="sidebar__subtitle">Chargement...</div>
        </div>
      </aside>
    );
  }

  return (
    <aside className="sidebar">
      <div className="sidebar__header">
        <div className="sidebar__brand">
          <img
            src={Logo}
            alt="Logo IFSI App"
            className="sidebar__logo"
          />
          <span>IFSI App</span>
        </div>
      </div>

      <nav className="sidebar__nav">
        {sidebarSections.map((section) => (
          <div
            key={section.title ?? "section"}
            className="sidebar__section"
          >
            {section.title && (
              <p className="sidebar__section-title">{section.title}</p>
            )}

            <ul className="sidebar__menu">
              {section.items.map((item) => {
                const Icon = item.icon;

                return (
                  <li key={item.to} className="sidebar__menu-item">
                    <NavLink
                      to={item.to}
                      end={item.exact ?? false}
                      className={({ isActive }) =>
                        `sidebar__link ${isActive ? "sidebar__link--active" : ""}`
                      }
                    >
                      {Icon && (
                        <span className="sidebar__icon">
                          <Icon size={18} />
                        </span>
                      )}
                      <span>{item.label}</span>
                    </NavLink>

                    {item.children && item.children.length > 0 && (
                      <ul className="sidebar__submenu">
                        {item.children.map((child) => (
                          <li key={child.to}>
                            <NavLink
                              to={child.to}
                              className={({ isActive }) =>
                                `sidebar__sublink ${
                                  isActive ? "sidebar__sublink--active" : ""
                                }`
                              }
                            >
                              {child.label}
                            </NavLink>
                          </li>
                        ))}
                      </ul>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
    </aside>
  );
}