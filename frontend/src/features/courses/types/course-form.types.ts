export const COURSE_STATUSES = ["DRAFT", "PUBLISHED", "ARCHIVED"] as const;
export type CourseStatus = (typeof COURSE_STATUSES)[number];

export const COURSE_DOC_MODES = [
  "CLASSIC",
  "SLIDE",
  "SEMI_MANUAL",
  "MANUAL",
] as const;
export type CourseDocMode = (typeof COURSE_DOC_MODES)[number];

export const COURSES_VIEW_MODES = ["table", "card"] as const;
export type CoursesViewMode = (typeof COURSES_VIEW_MODES)[number];

export const COURSE_STATUS_LABELS: Record<CourseStatus, string> = {
  DRAFT: "Draft",
  PUBLISHED: "Published",
  ARCHIVED: "Archived",
};

export const COURSE_DOC_MODE_LABELS: Record<CourseDocMode, string> = {
  CLASSIC: "Classic",
  SLIDE: "Slide",
  SEMI_MANUAL: "Semi-manual",
  MANUAL: "Manual",
}

export const COURSE_STATUS_OPTIONS: Array<{
  value: CourseStatus;
  label: string;
}> = COURSE_STATUSES.map((status) => ({
  value: status,
  label: COURSE_STATUS_LABELS[status],
}));

export const COURSE_DOC_MODE_OPTIONS: Array<{
  value: CourseDocMode;
  label: string;
}> = COURSE_DOC_MODES.map((mode) => ({
  value: mode,
  label: COURSE_DOC_MODE_LABELS[mode],
}));

export function isCourseStatus(value: string): value is CourseStatus {
  return COURSE_STATUSES.includes(value as CourseStatus);
}

export function isCourseDocMode(value: string): value is CourseDocMode {
  return COURSE_DOC_MODES.includes(value as CourseDocMode);
}

export function getCourseStatusLabel(status: CourseStatus): string {
  return COURSE_STATUS_LABELS[status];
}

export function getCourseDocModeLabel(mode: CourseDocMode): string {
  return COURSE_DOC_MODE_LABELS[mode];
}

/* =========================
   LIST / DETAILS
========================= */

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

export type CourseDetailsTabKey =
  | "general"
  | "sources"
  | "sections"
  | "versions"
  | "tags";

export interface CourseSourcePreview {
  id: number;
  name: string;
  type: "pdf" | "slide" | "doc";
  sizeLabel?: string;
}

export interface CourseDetailSection {
  id: number;
  order: number;
  title: string;
  shortDescription: string;
}

export interface CourseVersionItem {
  id: number;
  label: string;
  status: "current" | "archived";
  updatedAt: string;
  updatedBy: string;
}



export interface CourseDetails {
  id: number;
  code: string;
  ueCode: string;
  status: CourseStatus;
  docMode: CourseDocMode;
  title: string;
  coverImage?: string;
  shortDescription: string;
  description: string;
  learningObjectives: string[];
  academicYear: string;
  semester: string;
  instructorName: string;
  credits: number;
  estimatedHours: number;
  sections: CourseDetailSection[];
  sources: CourseSourcePreview[];
  versions: CourseVersionItem[];
}

export interface CourseDetailResponseApi {
  id: number;
  ue_id: number;
  ue_code?: string | null;
  ue_title?: string | null;
  code: string;
  slug: string | null;
  title: string;
  description: string | null;
  description_short: string | null;
  semester_no: number | null;
  year_no: number | null;
  ects: number | null;
  order_no?: number | null;
  doc_mode: string;
  status: string;
  is_active: boolean;
  cover_asset_id?: number | null;
  cover_url?: string | null;
  published_version_id?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
  tags?: unknown[];
  versions?: unknown[];
  sources?: unknown[];
  sections?: unknown[];
}

/* =========================
   CREATE COURSE - BACKEND FIRST
========================= */

export type CourseCreateStepKey =
  | "course-information"
  | "source-document"
  | "pedagogical-settings"
  | "classification-publishing"
  | "review-confirmation";

export interface CourseCreateDescriptions {
  short: string;
  full: string;
}

export interface CourseCreateSectionForm {
  id: string;
  title: string;
  description: string;
  order: number;
}

export interface CourseCreateFormValues {
  title: string;
  code: string;
  ue_code: string;
  slug: string;
  descriptions: {
    short: string;
    full: string;
  };

  pdf: File | null;
  cover: File | null;
  language: string;
  doc_mode: "CLASSIC" | "SLIDE" | "SEMI_MANUAL" | "MANUAL";

  semester: string;
  year: string;
  ects: number;
  version: string;
  sections: {
    id: string;
    title: string;
    description: string;
    order: number;
  }[];

  tag_ids: number[];
  new_tags: string[];
  status: "DRAFT" | "PUBLISHED" | "ARCHIVED";
  is_active: boolean;
}

export interface CourseCreateStepErrors {
  title?: string;
  code?: string;
  ue_code?: string;
  slug?: string;
  descriptionsShort?: string;
  descriptionsFull?: string;

  pdf?: string;
  language?: string;
  doc_mode?: string;

  semester?: string;
  year?: string;
  ects?: string;
  version?: string;
  sections?: string;

  status?: string;
  is_active?: string;
}

export type CourseCreateSubmitState =
  | "idle"
  | "saving_draft"
  | "creating"
  | "success"
  | "error";

export interface CourseCreateSubmissionResult {
  success: boolean;
  message: string;
  courseId?: number;
  versionId?: number;
  sourceId?: number;
}

export interface CourseCreateDraftStorage {
  title: string;
  code: string;
  ue_code: string;
  slug: string;
  descriptions: CourseCreateDescriptions;

  language: string;
  doc_mode: CourseDocMode;

  semester: string;
  year: string;
  ects: number;
  version: string;
  sections: CourseCreateSectionForm[];

  tags: string[];
  status: CourseStatus;
  is_active: boolean;

  pdfName?: string | null;
  coverName?: string | null;
}

export type CourseCreateNoticeType = "success" | "error" | "info";

export interface CourseCreateNotice {
  type: CourseCreateNoticeType;
  message: string;
}

export interface CourseTagItemApi {
  id: number;
  label: string;
  slug: string;
  description?: string | null;
}

export interface CourseTagsResponseApi {
  items: CourseTagItemApi[];
  total: number;
}