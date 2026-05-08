import type { CourseCreateFormValues } from "../types/course-form.types";
import type { CourseListItem } from "../types/course.type";

function appendJsonBlob(formData: FormData, key: string, value: unknown){
    formData.append(
        key,
        new Blob([JSON.stringify(value)], {type: "application/json"})
    )
}

export function mapCourseCreateFormToFormData(
  values: CourseCreateFormValues
): FormData {
  const formData = new FormData();


  if(values.pdf){
    formData.append("pdf_file", values.pdf)
  }

  if(values.cover){
    formData.append("cover_file", values.cover)
  }

  formData.append("title", values.title);
  formData.append("code", values.code)
  formData.append("ue_code", values.ue_code)

  if(values.slug.trim()){
   formData.append("slug", values.slug) 
  }
  
  if(values.descriptions.full.trim()){
    formData.append("description", values.descriptions.full.trim());
  }

  if(values.descriptions.short.trim()){
    formData.append("description_short", values.descriptions.short.trim());
  }

  formData.append("language", values.language)
  formData.append("doc_mode", values.doc_mode)

  if (values.semester.trim()) {
    const semesterNo = Number(values.semester.replace(/^S/i, ""));
    if (!Number.isNaN(semesterNo)) {
      formData.append("semester_no", String(semesterNo));
    }
  }

  if (values.year.trim()) {
  const yearNo = Number(values.year);
  if (!Number.isNaN(yearNo)) {
    formData.append("year_no", String(yearNo));
  }
}

  formData.append("ects", String(values.ects));
  formData.append("order_no", "0");
  formData.append("doc_mode", values.doc_mode);
  formData.append("version", values.version)

  const isSlideMode = values.doc_mode === "SLIDE";
  formData.append("slide_mode", String(isSlideMode));

  formData.append("version_label", values.version || "v1.0");
  formData.append("source_type", "UPLOAD");
  formData.append("source_role", "PRIMARY");
  formData.append("images_policy", "AUTO");
  formData.append("language", values.language || "fr");

  formData.append("create_sections", "false");

  formData.append("status", values.status);
  formData.append("is_active", String(values.is_active));

  if (values.tag_ids.length > 0) {
  formData.append("tag_ids", values.tag_ids.join(","));
}

if (values.new_tags.length > 0) {
  formData.append("new_tags", values.new_tags.join(","));
}
  
  return formData;
}

export function mapApiCourseToListItem(course: any): CourseListItem {
  return {
    id: course.id,
    code: course.code,
    title: course.title,

    shortDescription:
      course.description_short ?? "Aucune description courte.",

    ueCode: course.ue_code ?? "UE",
    ueLabel: course.ue_title ?? course.ue_label ?? course.ue_code ?? "UE inconnue",

    semester:
      course.semester_no !== null && course.semester_no !== undefined
        ? `S${course.semester_no}`
        : "—",

    docMode: course.doc_mode,
    status: course.status,

    sourcesCount: course.sources_count ?? 0,
    sectionsCount: course.sections_count ?? 0,

    updatedAt: course.updated_at
      ? new Date(course.updated_at).toLocaleDateString("fr-FR")
      : "—",

    coverImage: course.cover_url ?? null,

    tags: Array.isArray(course.tags)
      ? course.tags.map((tag: any) => tag.label ?? tag.name ?? String(tag))
      : [],
  };
}