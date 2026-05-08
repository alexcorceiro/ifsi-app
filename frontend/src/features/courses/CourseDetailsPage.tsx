import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";

import "./css/CourseDetails.css";

import CourseDetailsHeader from "./components/course-details/CourseDetailsHeader";
import CourseDetailsTabs from "./components/course-details/CourseDetailsTabs";
import CourseGeneralInfoTab from "./components/course-details/CourseGeneralInfoTab";
import CourseMetadataSiderBar from "./components/course-details/CourseMetadataSiderBar";
import CourseOperationsPanel from "./components/course-details/CourseOperationsPanel";
import CourseSourcesPreview from "./components/course-details/CourseSourcesPreview";
import CourseSectionPreview from "./components/course-details/CourseSectionPreview";

import {
  CourseDetailApi,
  getCourseDetail,
  listCourseSections,
  type CourseDetailResponseApi,
  type CourseSectionApi,
  type CourseSourceApi,
  type CourseVersionApi,
} from "./api/courses.api";


import { apiClient } from "../../shared/api/client";

import type {
  CourseDetails,
  CourseDetailsTabKey,
  CourseDocMode,
  CourseSourcePreview,
  CourseStatus,
  CourseVersionPreview,
} from "./types/course.type";


function normalizeStatus(status?: string | null): CourseStatus {
  if (status === "PUBLISHED" || status === "DRAFT" || status === "ARCHIVED") {
    return status;
  }

  return "DRAFT";
}

function normalizeDocMode(docMode?: string | null): CourseDocMode {
  if (
    docMode === "CLASSIC" ||
    docMode === "SLIDE" ||
    docMode === "SEMI_MANUAL" ||
    docMode === "MANUAL"
  ) {
    return docMode;
  }

  return "CLASSIC";
}

function normalizeTags(tags?: unknown[] | null): string[] {
  if (!Array.isArray(tags)) {
    return [];
  }

  return tags
    .map((tag) => {
      if (typeof tag === "string") {
        return tag;
      }

      if (typeof tag === "object" && tag !== null) {
        const record = tag as Record<string, unknown>;

        if (typeof record.label === "string") {
          return record.label;
        }

        if (typeof record.name === "string") {
          return record.name;
        }

        if (typeof record.title === "string") {
          return record.title;
        }
      }

      return null;
    })
    .filter((tag): tag is string => Boolean(tag));
}


function normalizeSourceType(
  source: CourseSourceApi
): CourseSourcePreview["type"] {
  const rawType = `${source.source_type ?? source.mime_type ?? ""}`.toLowerCase();

  if (rawType.includes("pdf")) {
    return "pdf";
  }

  if (
    rawType.includes("slide") ||
    rawType.includes("presentation") ||
    rawType.includes("ppt")
  ) {
    return "slide";
  }

  return "doc";
}

function formatDate(value?: string | null): string {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return date.toLocaleDateString("fr-FR");
}

function getCoverUrl(coverUrl?: string | null): string | null {
  if (!coverUrl) return null;

  if (coverUrl.startsWith("http")) {
    return coverUrl;
  }

  const baseURL = apiClient.defaults.baseURL ?? "http://127.0.0.1:8000";

  return `${baseURL}${coverUrl}`;
}

function formatSourceSize(source: CourseSourceApi): string | undefined {
  const size = source.file_size ?? source.size_bytes;

  if (!size || size <= 0) {
    return undefined;
  }

  if (size < 1024 * 1024) {
    return `${Math.round(size / 1024)} Ko`;
  }

  return `${(size / 1024 / 1024).toFixed(1)} Mo`;
}

function normalizeVersionStatus(
  status?: string | null
): "current" | "archived" | "draft" {
  if (status === "ARCHIVED") return "archived";
  if (status === "DRAFT") return "draft";

  return "current";
}


function mapCourseDetailToViewModel(
  courseResponse: CourseDetailApi,
  sectionsResponse: CourseSectionApi[]
): CourseDetails {
  const sources: CourseSourceApi[] = Array.isArray(courseResponse.sources)
    ? courseResponse.sources
    : [];

  const versions: CourseVersionApi[] = Array.isArray(courseResponse.versions)
    ? courseResponse.versions
    : [];

  return {
    id: courseResponse.id,
    code: courseResponse.code ?? "—",
    title: courseResponse.title ?? "Cours sans titre",
    slug: courseResponse.slug ?? "",
    ueCode: courseResponse.ue_code ?? "UE",

    shortDescription:
      courseResponse.description_short ?? "Aucune description courte.",
    description:
      courseResponse.description ?? "Aucune description complète.",

    status: normalizeStatus(courseResponse.status),
    docMode: normalizeDocMode(courseResponse.doc_mode),
    isActive: Boolean(courseResponse.is_active),

    academicYear: courseResponse.year_no
      ? `${courseResponse.year_no}e année`
      : "—",
    semester: courseResponse.semester_no
      ? `S${courseResponse.semester_no}`
      : "—",
    instructorName: "Non renseigné",
    credits: courseResponse.ects ?? "—",
    estimatedHours: "—",

    coverImage: getCoverUrl(courseResponse.cover_url),

    tags: normalizeTags(courseResponse.tags),

    learningObjectives: [
      "Comprendre les notions essentielles du cours.",
      "Identifier les points clés pour la pratique infirmière.",
      "Préparer efficacement les révisions à partir des contenus structurés.",
    ],

    sections: sectionsResponse.map((section, index) => ({
      id: section.id,
      order: section.position ?? section.order_no ?? index + 1,
      title: section.title,
      shortDescription:
        section.description ??
        section.content_md?.slice(0, 140) ??
        "Aucune description.",
    })),

    sources: sources.map((source, index): CourseSourcePreview => {
      const sizeLabel = formatSourceSize(source);

      return {
        id: source.source_id ?? source.id ?? index + 1,
        name:
          source.original_filename ??
          source.name ??
          `Source ${index + 1}`,
        type: normalizeSourceType(source),
        ...(sizeLabel ? { sizeLabel } : {}),
      };
    }),

    versions: versions.map((version): CourseVersionPreview => ({
      id: version.id,
      label:
        version.version_label ??
        version.label ??
        version.name ??
        `Version ${version.id}`,
      status: normalizeVersionStatus(version.status),
      updatedAt: formatDate(version.updated_at ?? version.created_at),
    })),
  };
}

export default function CourseDetailsPage() {
  const { courseId } = useParams();
  const [activeTab, setActiveTab] =
    useState<CourseDetailsTabKey>("general");

  const [course, setCourse] = useState<CourseDetails | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadCourseDetail() {
    const id = Number(courseId);

    if (!courseId || Number.isNaN(id)) {
      setError("Identifiant du cours invalide.");
      setCourse(null);
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      console.log("Chargement détail cours :", id);

      const courseResponse = await getCourseDetail(id);

      console.log("Course detail API :", courseResponse);

      let sectionsResponse: CourseSectionApi[] = [];

      try {
        const rawSections = await listCourseSections(id);

        console.log("Course sections API :", rawSections);

        sectionsResponse = Array.isArray(rawSections) ? rawSections : [];
      } catch (sectionsError) {
        console.warn("Impossible de charger les sections :", sectionsError);
        sectionsResponse = [];
      }

      const viewModel = mapCourseDetailToViewModel(
        courseResponse,
        sectionsResponse
      );

      setCourse(viewModel);
    } catch (err) {
      console.error("Erreur chargement détail cours :", err);

      setCourse(null);
      setError(
        err instanceof Error
          ? err.message
          : "Impossible d’afficher le détail du cours."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadCourseDetail();
  }, [courseId]);

  if (loading) {
    return (
      <main className="course-details-page">
        <div className="course-details-state">Chargement du cours...</div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="course-details-page">
        <div className="course-details-state course-details-state--error">
          <h2>Impossible d’afficher le cours</h2>
          <p>{error}</p>
        </div>
      </main>
    );
  }

  if (!course) {
    return (
      <main className="course-details-page">
        <div className="course-details-state course-details-state--error">
          <h2>Cours introuvable</h2>
          <p>Aucune donnée de cours n’a été retournée.</p>
        </div>
      </main>
    );
  }

  return (
    <section className="course-details-page">
      <CourseDetailsHeader course={course} />

      <CourseDetailsTabs activeTab={activeTab} onChange={setActiveTab} />

      <div className="course-details-layout">
        <main className="course-details-main">
          {activeTab === "general" && (
            <CourseGeneralInfoTab course={course} />
          )}

          {activeTab === "sources" && (
            <CourseSourcesPreview sources={course.sources} />
          )}

          {activeTab === "sections" && (
            <CourseSectionPreview
              sections={course.sections}
              showManageButton
            />
          )}

          {activeTab === "versions" && (
            <div className="course-details-card">
              <h2 className="course-details-card__title">Versions</h2>

              {course.versions.length > 0 ? (
                <div className="course-version-list">
                  {course.versions.map((version) => (
                    <div key={version.id} className="course-version-item">
                      <strong>{version.label}</strong>
                      <span>{version.updatedAt}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="course-details-card__text">
                  Aucune version disponible.
                </p>
              )}
            </div>
          )}

          {activeTab === "tags" && (
            <div className="course-details-card">
              <h2 className="course-details-card__title">Tags</h2>

              {course.tags.length > 0 ? (
                <div className="course-details-tags">
                  {course.tags.map((tag) => (
                    <span key={tag}>{tag}</span>
                  ))}
                </div>
              ) : (
                <p className="course-details-card__text">
                  Aucun tag associé à ce cours.
                </p>
              )}
            </div>
          )}
        </main>

        <aside className="course-details-sidebar">
          <CourseMetadataSiderBar course={course} />
          <CourseOperationsPanel />
        </aside>
      </div>
    </section>
  );
}