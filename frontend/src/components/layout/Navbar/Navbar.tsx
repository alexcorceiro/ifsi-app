import "./Navebar.css";
import React from "react";
import { useNavigate } from "react-router-dom";

import Box from "@mui/material/Box";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import Avatar from "@mui/material/Avatar";
import Divider from "@mui/material/Divider";
import IconButton from "@mui/material/IconButton";
import ListItemIcon from "@mui/material/ListItemIcon";

import AdminPanelSettingsIcon from "@mui/icons-material/AdminPanelSettings";
import PersonOutlineIcon from "@mui/icons-material/PersonOutline";
import TrendingUpIcon from "@mui/icons-material/TrendingUp";
import SettingsIcon from "@mui/icons-material/Settings";
import LogoutIcon from "@mui/icons-material/Logout";
import NotificationsNoneIcon from "@mui/icons-material/NotificationsNone";
import AutoStoriesIcon from "@mui/icons-material/AutoStories";

import { fetchMe, logoutUser } from "../../../features/auth/api/auth.api";
import {
  clearAuthSession,
  getAccessToken,
} from "../../../features/auth/hooks/auth.storage";
import type { AuthMeResponse } from "../../../features/auth/schemas/auth.schema";

function normalizeRoleLabel(label?: string): string {
  return (label ?? "").trim().toLowerCase();
}

function getRoleLabels(user: AuthMeResponse | null): string[] {
  return (user?.roles ?? []).map((role) => normalizeRoleLabel(role.label));
}

function hasAnyBackofficeRole(user: AuthMeResponse | null): boolean {
  const roles = getRoleLabels(user);

  return roles.some((role) =>
    ["professeur", "gestionnaire", "administrateur"].includes(role)
  );
}

export default function Navbar() {
  const navigate = useNavigate();

  const [user, setUser] = React.useState<AuthMeResponse | null>(null);
  const [isLoadingUser, setIsLoadingUser] = React.useState(true);
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);

  const open = Boolean(anchorEl);

  React.useEffect(() => {
    let isMounted = true;

    async function loadCurrentUser() {
      const accessToken = getAccessToken();

      if (!accessToken) {
        if (isMounted) {
          setUser(null);
          setIsLoadingUser(false);
        }
        return;
      }

      try {
        const me = await fetchMe();

        if (!isMounted) return;

        setUser(me);
      } catch (error) {
        console.error("Erreur récupération profil /auth/me :", error);

        if (!isMounted) return;

        clearAuthSession();
        setUser(null);
        navigate("/login", { replace: true });
      } finally {
        if (isMounted) {
          setIsLoadingUser(false);
        }
      }
    }

    loadCurrentUser();

    return () => {
      isMounted = false;
    };
  }, [navigate]);

  const fullName =
    `${user?.first_name ?? ""} ${user?.last_name ?? ""}`.trim() || "Utilisateur";

  const subtitle = user?.pseudo || user?.email || "Compte utilisateur";
  const avatarLetter = fullName.charAt(0).toUpperCase() || "U";
  const canAccessBackoffice = hasAnyBackofficeRole(user);

  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    if (isLoadingUser) return;
    setAnchorEl(event.currentTarget);
  };

  const handleProfileKeyDown = (event: React.KeyboardEvent<HTMLElement>) => {
    if (isLoadingUser) return;

    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      setAnchorEl(event.currentTarget);
    }
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };

  const handleNavigate = (path: string) => {
    handleMenuClose();
    navigate(path);
  };

  const handleLogout = async () => {
    try {
      await logoutUser();
    } catch (error) {
      console.warn("Erreur logout API :", error);
    } finally {
      clearAuthSession();
      setUser(null);
      handleMenuClose();
      navigate("/login", { replace: true });
    }
  };

  return (
    <header className="navbar">
      <div className="navbar__search">
        <input
          type="text"
          placeholder="Recherche intelligente (Ctrl + K)"
          aria-label="Recherche intelligente"
        />
      </div>

      <div className="navbar__actions">
        <button
          type="button"
          className="navbar__due-btn"
          onClick={() => navigate("/flashcards")}
        >
          <AutoStoriesIcon fontSize="small" />
          <span>12 flashcards à revoir</span>
        </button>

        <button
          type="button"
          className="navbar__icon-btn"
          aria-label="Notifications"
        >
          <NotificationsNoneIcon fontSize="small" />
        </button>

        <Box className="navbar__profile-box">
          <div
            className={`navbar__profile-trigger ${
              isLoadingUser ? "navbar__profile-trigger--disabled" : ""
            }`}
            onClick={handleMenuOpen}
            onKeyDown={handleProfileKeyDown}
            aria-controls={open ? "account-menu" : undefined}
            aria-haspopup="menu"
            aria-expanded={open ? "true" : "false"}
            role="button"
            tabIndex={isLoadingUser ? -1 : 0}
          >
            <div className="navbar__profile-text">
              <strong>{isLoadingUser ? "Chargement..." : fullName}</strong>
              <span>{isLoadingUser ? "Profil..." : subtitle}</span>
            </div>

            <IconButton
              size="small"
              className="navbar__avatar-button"
              tabIndex={-1}
              aria-hidden="true"
            >
              <Avatar sx={{ width: 36, height: 36 }}>{avatarLetter}</Avatar>
            </IconButton>
          </div>
        </Box>

        <Menu
          anchorEl={anchorEl}
          id="account-menu"
          open={open}
          onClose={handleMenuClose}
          transformOrigin={{ horizontal: "right", vertical: "top" }}
          anchorOrigin={{ horizontal: "right", vertical: "bottom" }}
          slotProps={{
            paper: {
              elevation: 0,
              sx: {
                overflow: "visible",
                filter: "drop-shadow(0px 8px 24px rgba(15, 23, 42, 0.16))",
                mt: 1.5,
                minWidth: 240,
                borderRadius: 3,
                border: "1px solid #e7edf5",
                "& .MuiAvatar-root": {
                  width: 34,
                  height: 34,
                  ml: -0.5,
                  mr: 1,
                },
                "&::before": {
                  content: '""',
                  display: "block",
                  position: "absolute",
                  top: 0,
                  right: 18,
                  width: 10,
                  height: 10,
                  bgcolor: "background.paper",
                  transform: "translateY(-50%) rotate(45deg)",
                  zIndex: 0,
                  borderLeft: "1px solid #e7edf5",
                  borderTop: "1px solid #e7edf5",
                },
              },
            },
          }}
        >
          <div className="navbar__menu-header">
            <Avatar>{avatarLetter}</Avatar>
            <div className="navbar__menu-user">
              <strong>{fullName}</strong>
              <span>{subtitle}</span>
            </div>
          </div>

          <Divider />

          <MenuItem onClick={() => handleNavigate("/profile")}>
            <ListItemIcon>
              <PersonOutlineIcon fontSize="small" />
            </ListItemIcon>
            Mon profil
          </MenuItem>

          <MenuItem onClick={() => handleNavigate("/progress")}>
            <ListItemIcon>
              <TrendingUpIcon fontSize="small" />
            </ListItemIcon>
            Ma progression
          </MenuItem>

          <MenuItem onClick={() => handleNavigate("/settings")}>
            <ListItemIcon>
              <SettingsIcon fontSize="small" />
            </ListItemIcon>
            Paramètres
          </MenuItem>

          {canAccessBackoffice && (
            <MenuItem onClick={() => handleNavigate("/admin")}>
              <ListItemIcon>
                <AdminPanelSettingsIcon fontSize="small" />
              </ListItemIcon>
              Espace de gestion
            </MenuItem>
          )}

          <Divider />

          <MenuItem onClick={handleLogout}>
            <ListItemIcon>
              <LogoutIcon fontSize="small" />
            </ListItemIcon>
            Se déconnecter
          </MenuItem>
        </Menu>
      </div>
    </header>
  );
}