// src/components/navigation/Sidebar/sidebar.config.ts

import {
  Home,
  Library,
  BookOpen,
  Layers,
  Search,
  TrendingUp,
  GraduationCap,
  FolderKanban,
  Users,
  NotebookPen,
  Tags,
  BarChart3,
  Shield,
  Settings,
  UserCog,
} from "lucide-react";

import type { SiderbarSection } from "../types/siderbar.types";

export const SIDERBAR_SECTIONS: SiderbarSection[] = [
  {
    title: "Navigation",
    items: [
      {
        label: "Accueil",
        to: "/home",
        icon: Home,
        requiredRole: "etudiant",
      },
      {
        label: "Bibliothèque",
        to: "/library",
        icon: Library,
        requiredRole: "etudiant",
      },
      {
        label: "Révision",
        to: "/revision-sheets",
        icon: BookOpen,
        requiredRole: "etudiant",
      },
      {
        label: "Flashcards",
        to: "/flashcards",
        icon: Layers,
        requiredRole: "etudiant",
      },
      {
        label: "Collections",
        to: "/collections",
        icon: FolderKanban,
        requiredRole: "etudiant",
      },
      {
        label: "Recherche",
        to: "/search",
        icon: Search,
        requiredRole: "etudiant",
      },
      {
        label: "Progression",
        to: "/progress",
        icon: TrendingUp,
        requiredRole: "etudiant",
      },
    ],
  },
  {
    title: "Pédagogie",
    items: [
      {
        label: "Mes cours",
        to: "/teacher/courses",
        icon: GraduationCap,
        requiredRole: "professeur",
      },
      {
        label: "Gestion des contenus",
        to: "/teacher/content",
        icon: NotebookPen,
        requiredRole: "professeur",
      },
      {
        label: "Suivi étudiants",
        to: "/teacher/students",
        icon: Users,
        requiredRole: "professeur",
      },
    ],
  },
  {
    title: "Gestion",
    items: [
      {
        label: "Gestion UE",
        to: "/management/ue",
        icon: BookOpen,
        requiredRole: "gestionnaire",
      },
      {
        label: "Gestion cours",
        to: "/management/courses",
        icon: GraduationCap,
        requiredRole: "gestionnaire",
      },
      {
        label: "Gestion tags",
        to: "/management/tags",
        icon: Tags,
        requiredRole: "gestionnaire",
      },
      {
        label: "Analytics",
        to: "/management/analytics",
        icon: BarChart3,
        requiredRole: "gestionnaire",
      },
    ],
  },
  {
    title: "Administration",
    items: [
      {
        label: "Gestion utilisateurs",
        to: "/admin/users",
        icon: UserCog,
        requiredRole: "administrateur",
      },
      {
        label: "Rôles / permissions",
        to: "/admin/rbac",
        icon: Shield,
        requiredRole: "administrateur",
      },
      {
        label: "Configuration système",
        to: "/admin/settings",
        icon: Settings,
        requiredRole: "administrateur",
      },
    ],
  },
];