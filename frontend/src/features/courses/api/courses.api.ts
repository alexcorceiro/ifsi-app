import { apiClient , getAuthConfig, extractApiError} from "../../../shared/api/client";
import type { CourseCreateFormValues, CourseCreateSubmissionResult } from "../types/course-form.types";
import { mapCourseCreateFormToFormData } from "../utils/course-mapper.api";
import type { CourseListItemApi, CourseListResponseApi, DraftListItemApi, DraftListResponseApi, DraftPublishResultApi, UpdateCoursePayload,  CreateCourseSectionPayload, CourseSectionCreateResultApi} from "../types/course.type";

export interface CourseSourceApi {
  id?: number;
  source_id?: number;

  course_id?: number | null;

  name?: string | null;
  original_filename?: string | null;

  mime_type?: string | null;
  source_type?: string | null;
  source_role?: string | null;

  file_size?: number | null;
  size_bytes?: number | null;

  created_at?: string | null;
  updated_at?: string | null;
}

export interface CourseVersionApi {
  id: number;
  course_id?: number;

  version_label?: string | null;
  label?: string | null;
  name?: string | null;

  status?: string | null;

  created_at?: string | null;
  updated_at?: string | null;
}

export interface CourseSectionApi {
  id: number;
  course_id?: number;
  version_id?: number | null;

  position?: number | null;
  order_no?: number | null;

  title: string;

  description?: string | null;
  content_md?: string | null;

  section_type?: string | null;
  estimated_minutes?: number | null;
  difficulty?: string | null;

  created_at?: string | null;
  updated_at?: string | null;
}

export interface CourseDetailApi {
  id: number;
  ue_id?: number | null;
  ue_code?: string | null;

  code: string;
  slug?: string | null;
  title: string;

  description?: string | null;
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

  tags?: unknown[] | null;

  created_at?: string | null;
  updated_at?: string | null;

  sources?: CourseSourceApi[] | null;
  versions?: CourseVersionApi[] | null;
}

export type CourseDetailResponseApi = CourseDetailApi;

function extractIds(data: unknown): {
  courseId?: number;
  versionId?: number;
  sourceId?: number;
} {
  if (typeof data !== "object" || data === null) {
    return {};
  }

  const record = data as Record<string, unknown>;

  return {
    courseId:
      typeof record.course_id === "number"
        ? record.course_id
        : typeof record.id === "number"
        ? record.id
        : undefined,
    versionId:
      typeof record.version_id === "number" ? record.version_id : undefined,
    sourceId:
      typeof record.source_id === "number" ? record.source_id : undefined,
  };
}

async function requestCourseMutation(
  endpoint: string,
  values: CourseCreateFormValues
): Promise<CourseCreateSubmissionResult> {
  try {
    const formData = mapCourseCreateFormToFormData(values);

    const response = await apiClient.post(endpoint, formData, getAuthConfig());

    const { courseId, versionId, sourceId } = extractIds(response.data);

    return {
      success: true,
      message:
        typeof response.data?.message === "string"
          ? response.data.message
          : "Opération effectuée avec succès.",
      courseId,
      versionId,
      sourceId,
    };
  } catch (error) {
    return {
      success: false,
      message: extractApiError(error, "Une erreur API est survenue."),
    };
  }
}

export async function createCourseSectionsBatch(
  courseId: number,
  versionId: number,
  sections: CourseCreateFormValues["sections"]
): Promise<void> {
  for (const section of sections) {
    await createCourseSection(courseId, {
      version_id: versionId,
      parent_id: null,
      position: section.order,
      title: section.title,
      content_md: section.description,
      section_type: "standard",
      pedagogical_objectives: [],
      estimated_minutes: 0,
      difficulty: "intermediate",
    });
  }
}

/* =========================
   CREATE / DRAFT / PUBLISH
========================= */

export async function saveCourseDraft(
  values: CourseCreateFormValues
): Promise<CourseCreateSubmissionResult> {
  const draftValues: CourseCreateFormValues = {
    ...values,
    status: "DRAFT",
  };

  return requestCourseMutation("/api/course/create", draftValues);
}

export async function createCourse(
  values: CourseCreateFormValues
): Promise<CourseCreateSubmissionResult> {
  const publishedValues: CourseCreateFormValues = {
    ...values,
    status: "PUBLISHED",
  };

  return requestCourseMutation("/api/course/create", publishedValues);
}

export async function publishDraftCourse(
  courseId: number
): Promise<DraftPublishResultApi> {
  try {
    const response = await apiClient.post<DraftPublishResultApi>(
      `/api/course/draft/${courseId}/publish`,
      undefined,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de publier le draft.")
    );
  }
}

export async function createCourseSection(
  courseId: number,
  payload: CreateCourseSectionPayload
): Promise<CourseSectionCreateResultApi> {
  try {
    const response = await apiClient.post<CourseSectionCreateResultApi>(
      `/api/course/${courseId}/sections`,
      payload,
      getAuthConfig({
        headers: {
          "Content-Type": "application/json",
        },
      })
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, `Impossible de créer la section "${payload.title}".`)
    );
  }
}

export async function updateCourseStatus(
  courseId: number,
  status: "DRAFT" | "PUBLISHED" | "ARCHIVED"
) {
  try {
    const formData = new FormData();
    formData.append("status", status);

    const response = await apiClient.patch(
      `/api/course/${courseId}`,
      formData,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de mettre à jour le statut du cours.")
    );
  }
}

export interface CourseTagItemApi {
  id: number;
  label: string;
  slug:  string;
  description?: string | null;
}

export interface CourseTagsResponseApi {
  items: CourseTagItemApi[];
  total: number;
}

/* =========================
   GET - COURSES
========================= */

export async function listCourses(params?: {
  page?: number;
  pageSize?: number;
  q?: string;
  ueId?: number;
  semesterNo?: number;
  yearNo?: number;
  status?: string;
  isActive?: boolean;
}): Promise<CourseListResponseApi> {
  try {
    const response = await apiClient.get<CourseListResponseApi>(
      "/api/course",
      getAuthConfig({
        params: {
          page: params?.page ?? 1,
          page_size: params?.pageSize ?? 10,
          q: params?.q || undefined,
          ue_id: params?.ueId || undefined,
          semester_no: params?.semesterNo || undefined,
          year_no: params?.yearNo || undefined,
          status: params?.status || undefined,
          is_active: params?.isActive,
        },
      })
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de récupérer les cours.")
    );
  }
}

export async function getCourseDetail(
  courseId: number
): Promise<CourseDetailResponseApi> {
  const response = await apiClient.get<CourseDetailResponseApi>(
    `/api/course/${courseId}`,
    getAuthConfig()
  );

  return response.data;
}


export async function listCourseSections(
  courseId: number
): Promise<CourseSectionApi[]> {
  try {
    const response = await apiClient.get<CourseSectionApi[]>(
      `/api/course/${courseId}/sections`,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de récupérer les sections du cours.")
    );
  }
}

/* =========================
   GET - DRAFTS
========================= */

export async function listDraftCourses(params?: {
  page?: number;
  pageSize?: number;
  q?: string;
}): Promise<DraftListResponseApi> {
  try {
    const response = await apiClient.get<DraftListResponseApi>(
      "/api/course/drafts",
      getAuthConfig({
        params: {
          page: params?.page,
          page_size: params?.pageSize,
          q: params?.q,
        },
      })
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de récupérer les drafts.")
    );
  }
}

export async function getDraftCourseDetail(
  courseId: number
): Promise<CourseDetailResponseApi> {
  try {
    const response = await apiClient.get<CourseDetailResponseApi>(
      `/api/course/draft/${courseId}`,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de récupérer le draft.")
    );
  }
}

/* =========================
   PATCH - COURSE / DRAFT
========================= */



function mapUpdateCoursePayloadToFormData(
  payload: UpdateCoursePayload
): FormData {
  const formData = new FormData();

  if (payload.ue_code !== undefined) formData.append("ue_code", payload.ue_code);
  if (payload.code !== undefined) formData.append("code", payload.code);
  if (payload.slug !== undefined) formData.append("slug", payload.slug);
  if (payload.title !== undefined) formData.append("title", payload.title);
  if (payload.description !== undefined) {
    formData.append("description", payload.description);
  }
  if (payload.description_short !== undefined) {
    formData.append("description_short", payload.description_short);
  }
  if (payload.semester_no !== undefined) {
    formData.append("semester_no", String(payload.semester_no));
  }
  if (payload.year_no !== undefined) {
    formData.append("year_no", String(payload.year_no));
  }
  if (payload.ects !== undefined) {
    formData.append("ects", String(payload.ects));
  }
  if (payload.order_no !== undefined) {
    formData.append("order_no", String(payload.order_no));
  }
  if (payload.doc_mode !== undefined) {
    formData.append("doc_mode", payload.doc_mode);
  }
  if (payload.status !== undefined) {
    formData.append("status", payload.status);
  }
  if (payload.is_active !== undefined) {
    formData.append("is_active", String(payload.is_active));
  }
  if (payload.cover_asset_id !== undefined) {
    formData.append("cover_asset_id", String(payload.cover_asset_id));
  }
  if (payload.tag_ids && payload.tag_ids.length > 0) {
    formData.append("tag_ids", payload.tag_ids.join(","));
  }
  if (payload.new_tags && payload.new_tags.length > 0) {
    formData.append("new_tags", payload.new_tags.join(","));
  }

  return formData;
}

export async function patchCourse(
  courseId: number,
  payload: UpdateCoursePayload
): Promise<CourseDetailResponseApi> {
  try {
    const formData = mapUpdateCoursePayloadToFormData(payload);

    const response = await apiClient.patch<CourseDetailResponseApi>(
      `/api/course/${courseId}`,
      formData,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de mettre à jour le cours.")
    );
  }
}

/* =========================
   TAGS
========================= */


export async function listCourseTags(): Promise<CourseTagsResponseApi> {
  try {
    const response = await apiClient.get<CourseTagsResponseApi>(
      "/api/course/tags",
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de récupérer les tags.")
    );
  }
}


export async function deleteCourse (courseId: number) {
  try {
    const response = await apiClient.delete(
      `/api/course/${courseId}`,
      getAuthConfig()
    );

    return response.data;
  } catch (error) {
    throw new Error(
      extractApiError(error, "Impossible de supprimer le cours.")
    );
  }
}