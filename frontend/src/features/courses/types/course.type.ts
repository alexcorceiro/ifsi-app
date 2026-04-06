export type CourseStatus = "draft" | "published" | "urgent";
export type CourseDocMode = "classic" | "slide";
export type CoursesViewMode = "table" | "card";

export interface CourseListItem {
  id: number;
  code: string;
  title: string;
  ueLabel: string;
  ueCode: string;
  semester: number;
  status: CourseStatus;
  docMode: CourseDocMode;
  sourcesCount: number;
  sectionsCount: number;
  updatedAt: string;
  shortDescription: string;
  coverImage?: string;
  tags: string[];
}

export interface CoursesFilters {
  search: string;
  ue: string;
  status: string;
  semester: string;
}

export interface CoursesStats {
  published: number;
  drafts: number;
  urgent: number;
  totalSources: number;
}

export type CoursesManagementState = {
  viewMode: "table" | "card";
  search: string;
  ue: string;
  status: string;
  semester: string;
  page: number;
};