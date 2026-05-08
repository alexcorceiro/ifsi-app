export type CourseStatus = "DRAFT" | "PUBLISHED" | "ARCHIVED";
export type CourseDocMode = "CLASSIC" | "SLIDE" | "SEMI_MANUAL" | "MANUAL";
export type CoursesViewMode = "table" | "card";
export type CourseSourcePreviewType = "pdf" | "slide" | "doc";

export interface CourseListItem {
  id: number;

  code: string;
  title: string;
  shortDescription: string;

  ueCode: string;
  ueLabel: string;

  semester: string;

  docMode: CourseDocMode;
  status: CourseStatus;

  sourcesCount: number;
  sectionsCount: number;

  updatedAt: string;

  coverImage: string | null;

  tags: string[];
}

export interface UpdateCoursePayload {
  ue_code?: string;
  code?: string;
  slug?: string;
  title?: string;
  description?: string;
  description_short?: string;
  semester_no?: number;
  year_no?: number;
  ects?: number;
  order_no?: number;
  doc_mode?: string;
  status?: string;
  is_active?: boolean;
  cover_asset_id?: number;
  tag_ids?: number[];
  new_tags?: string[];
}

export interface CoursesFilters {
  search: string;
  ue: string; 
  status: "all" | CourseStatus;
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
  type: CourseSourcePreviewType;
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

export interface CourseVersionPreview {
  id: number;
  label: string;
  status: "current" | "archived" | "draft";
  updatedAt: string;
}

export interface CourseDetails {
  id: number;

  code: string;
  title: string;
  slug: string;
  ueCode: string;

  shortDescription: string;
  description: string;

  status: CourseStatus;
  docMode: CourseDocMode;
  isActive: boolean;

  academicYear: string;
  semester: string;
  instructorName: string;
  credits: number | string;
  estimatedHours: number | string;

  coverImage: string | null;

  tags: string[];
  learningObjectives: string[];

  sections: CourseDetailSection[];
  sources: CourseSourcePreview[];
  versions: CourseVersionPreview[];
}



export interface CourseListItemApi {
  id: number;
  ue_id: number;
  ue_code?: string | null;
  code: string;
  slug?: string | null;
  title: string;
  description_short?: string | null;
  semester_no?: number | null;
  year_no?: number | null;
  ects?: number | string | null;
  order_no?: number | null;
  doc_mode?: string | null;
  status?: string | null;
  is_active: boolean;
  cover_asset_id?: number | null;
  cover_url?: string | null;
  tags?: string[];
  created_at?: string | null;
  updated_at?: string | null;
  sources_count?: number;
  sections_count?: number;
}

export interface CourseListResponseApi {
  items: CourseListItemApi[];
  total: number;
  page: number;
  page_size: number;
}


export interface CourseCreateApiResult {
  ok: boolean;
  course_id: number;
  ue_id?: number;
  source_id?: number;
  version_id?: number;
  cover_asset_id?: number | null;
  doc_mode?: string;
  status?: string;
  created_sections_count?: number;
  attached_tag_ids?: number[];
  created_tag_labels?: string[];
  pdf_pages?: number;
  source_checksum_md5?: string;
  manual_images_count?: number;
}

export interface DraftListItemApi {
  id: number;
  ue_id: number;
  ue_code?: string | null;
  code: string;
  slug?: string | null;
  title: string;
  description_short?: string | null;
  semester_no?: number | null;
  year_no?: number | null;
  ects?: number | null;
  doc_mode: string;
  status: string;
  is_active: boolean;
  cover_asset_id?: number | null;
  cover_url?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface DraftListResponseApi {
  items: DraftListItemApi[];
  total: number;
  page: number;
  page_size: number;
}

export interface DraftPublishResultApi {
  ok: boolean;
  course_id: number;
  version_id: number;
  previous_status: string;
  new_status: string;
}

export interface CreateCourseSectionPayload {
  version_id: number;
  parent_id?: number | null;
  position: number;
  title: string;
  content_md?: string;
  section_type?: string;
  pedagogical_objectives?: string[];
  estimated_minutes?: number;
  difficulty?: string;
}

export interface CourseSectionCreateResultApi {
  ok?: boolean;
  id?: number;
  section_id?: number;
}

export interface CourseFilterUEOption {
  id: number;
  code: string;
  title: string;
}

