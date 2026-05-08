import type {
    CourseCreateDraftStorage, 
    CourseCreateFormValues
} from "../types/course-form.types"

const COURSE_CREATE_DRAFT_KEY= "ifsi.course-create.draft";

export function serializeCourseCreateDraft(
  values: CourseCreateFormValues
): CourseCreateDraftStorage {
  return {
    title: values.title,
    code: values.code,
    ue_code: values.ue_code,
    slug: values.slug,
    descriptions: values.descriptions,

    language: values.language,
    doc_mode: values.doc_mode,

    semester: values.semester,
    year: values.year,
    ects: values.ects,
    version: values.version,
    sections: values.sections,

    tags: values.tags,
    status: values.status,
    is_active: values.is_active,

    pdfName: values.pdf?.name ?? null,
    coverName: values.cover?.name ?? null,
  };
}




export function saveCourseCreateDraftToStorage(
  values: CourseCreateFormValues
): string {
  const payload = serializeCourseCreateDraft(values);
  localStorage.setItem(COURSE_CREATE_DRAFT_KEY, JSON.stringify(payload));
  return new Date().toISOString();
}

export function loadCourseCreateDraftFromStorage(): CourseCreateDraftStorage | null {
  const raw = localStorage.getItem(COURSE_CREATE_DRAFT_KEY);
  if (!raw) return null;

  try {
    return JSON.parse(raw) as CourseCreateDraftStorage;
  } catch (error) {
    console.error("Impossible de lire le brouillon local :", error);
    return null;
  }
}

export function clearCourseCreateDraftFromStorage() {
  localStorage.removeItem(COURSE_CREATE_DRAFT_KEY);
}