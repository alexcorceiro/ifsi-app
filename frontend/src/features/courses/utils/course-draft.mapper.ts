import type { CourseCreateFormValues } from "../types/course-form.types";

export function mapCourseCreateFormToBackendFormData(
  values: CourseCreateFormValues,
  options?: {
    forceStatus?: "DRAFT" | "PUBLISHED" | "ARCHIVED";
    createSections?: boolean;
  }
): FormData {
  const formData = new FormData();

  formData.append("ue_code", values.ue_code);
  formData.append("code", values.code);
  formData.append("title", values.title);

  if (values.slug.trim()) {
    formData.append("slug", values.slug);
  }

  if (values.descriptions.full.trim()) {
    formData.append("description", values.descriptions.full);
  }

  if (values.descriptions.short.trim()) {
    formData.append("description_short", values.descriptions.short);
  }

  if (values.semester) {
    const semesterNo = Number(values.semester.replace("S", ""));
    if (!Number.isNaN(semesterNo)) {
      formData.append("semester_no", String(semesterNo));
    }
  }

  if (values.year.trim()) {
    const parsedYear = Number(values.year.split("-")[0]);
    if (!Number.isNaN(parsedYear)) {
      formData.append("year_no", String(parsedYear));
    }
  }

  formData.append("ects", String(values.ects));
  formData.append("order_no", "0");
  formData.append("doc_mode", values.doc_mode);

  formData.append("status", options?.forceStatus ?? values.status);
  formData.append("is_active", String(values.is_active));

  formData.append("version_label", values.version || "v1.0");
  formData.append("source_type", "UPLOAD");
  formData.append("source_role", "PRIMARY");
  formData.append("images_policy", "AUTO");
  formData.append("language", values.language || "fr");
  formData.append(
    "create_sections",
    String(options?.createSections ?? false)
  );

  if (values.tags.length > 0) {
    formData.append("new_tags", values.tags.join(","));
  }

  if (values.pdf) {
    formData.append("pdf_file", values.pdf);
  }

  if (values.cover) {
    formData.append("cover_file", values.cover);
  }

  return formData;
}