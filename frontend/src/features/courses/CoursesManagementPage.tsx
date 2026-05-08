import { useEffect, useMemo, useState } from "react"
//import { useCourseManagement } from "./hooks/useCourseManagement"
import CoursePageHeader from "./components/management/CoursePageHeader"
import CourseCardView from "./components/management/CourseCardView"
import CourseFilterBar from "./components/management/CourseFilterBar"
import CourseTableView from "./components/management/CourseTableView"
import CoursePagination from "./components/management/CoursePagination"
import CourseStartsRow from "./components/management/CourseStartsRow"
import "./css/CoursesManagement.css";

import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Typography,
} from "@mui/material";

import {
  listCourses,
  updateCourseStatus,
  deleteCourse,
} from "./api/courses.api"

import { listUEs } from "./api/ue.api"

import { mapApiCourseToListItem } from "./utils/course-mapper.api"
import type { CourseListItemApi, CourseListItem, CoursesFilters,
   CoursesViewMode, CourseStatus, CourseDocMode, CourseFilterUEOption } from "./types/course.type"

const DEFAULT_FILTER: CoursesFilters = {
  search: "",
  ue: "all",
  status: "all",
  semester: "all"
}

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

function formatDate(value?: string | null): string {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return date.toLocaleDateString("fr-FR");
}

function normalizeCourse(course: CourseListItemApi): CourseListItem {
  return {
    id: course.id,

    code: course.code ?? "—",
    title: course.title ?? "Cours sans titre",
    shortDescription:
      course.description_short ?? "Aucune description courte.",

    ueCode: course.ue_code ?? "UE",
    ueLabel: course.ue_code ?? "UE inconnue",

    semester:
      course.semester_no !== null && course.semester_no !== undefined
        ? `S${course.semester_no}`
        : "—",

    docMode: normalizeDocMode(course.doc_mode),
    status: normalizeStatus(course.status),

    sourcesCount: course.sources_count ?? 0,
    sectionsCount: course.sections_count ?? 0,

    updatedAt: formatDate(course.updated_at),

    coverImage: course.cover_url ?? null,

    tags: Array.isArray(course.tags) ? course.tags : [],
  };
}

export default function CoursesManagementPage() {
  const [courses, setCourses ] = useState<CourseListItem[]>([])
  const [filters, setFilters ] = useState<CoursesFilters>(DEFAULT_FILTER)
  const [viewMode, setViewMode ] = useState<CoursesViewMode>("table")
  const [page, setPage ] = useState(1)
  const [totalItems, setTotalItems ] = useState(0)
  const [loading, setLoading] = useState(false)
  const [ueOptions, setUeOptions ] = useState<CourseFilterUEOption[]>([])
  const [error, setError] = useState("")
  const [courseToDelete, setCourseToDelete] = useState<CourseListItem | null>(null);
  const [deleteLoading, setDeleteLoading] = useState(false);
  const pageSize = 10;
  
  async function loadCourses(){
    try{
      setLoading(true)

      const response = await listCourses({
          page,
      pageSize,
      q: filters.search || undefined,
      ueId: filters.ue !== "all" ? Number(filters.ue) : undefined,
      status: filters.status !== "all" ? filters.status : undefined,
      semesterNo:
    filters.semester !== "all" ? Number(filters.semester) : undefined,
      })

      const items = Array.isArray(response.items) ? response.items : [];
      const normalizedCourses = items.map(normalizeCourse);

      setCourses(normalizedCourses);
      setTotalItems(response.total ?? normalizedCourses.length);
    }finally{
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadCourses()
  },[page, filters.search, filters.ue, filters.status, filters.semester])

  function handleFilterChange<K extends keyof CoursesFilters>(
    key: K,
    value: CoursesFilters[K]
  ){
    setFilters((prev) => ({ ...prev, [key]: value}))
    setPage(1)
  }
  
   async function handlePublish(courseId: number) {
    try {
      await updateCourseStatus(courseId, "PUBLISHED");
      await loadCourses();
    } catch (err) {
      alert(
        err instanceof Error
          ? err.message
          : "Impossible de publier le cours."
      );
    }
  }

  async function handleArchive(courseId: number) {
    try {
      await updateCourseStatus(courseId, "ARCHIVED");
      await loadCourses();
    } catch (err) {
      alert(
        err instanceof Error
          ? err.message
          : "Impossible d’archiver le cours."
      );
    }
  }

  function handleAskDelete(courseId: number) {
  const selectedCourse = courses.find((course) => course.id === courseId);

  if (!selectedCourse) return;

  setCourseToDelete(selectedCourse);
}

async function handleConfirmDelete() {
  if (!courseToDelete) return;

  try {
    setDeleteLoading(true);

    await deleteCourse(courseToDelete.id);
    await loadCourses();

    setCourseToDelete(null);
  } catch (err) {
    alert(
      err instanceof Error
        ? err.message
        : "Impossible de supprimer le cours."
    );
  } finally {
    setDeleteLoading(false);
  }
}

function handleCancelDelete() {
  if (deleteLoading) return;
  setCourseToDelete(null);
}

  async function loadUeOptions(){
    try{
      const response = await listUEs({
        page: 1,
        pageSize: 100,
        isActive: true
      })

      const options = (response.items ?? []).map((ue) => ({
        id: ue.id,
        code: ue.code,
        title: ue.title
      }))

      setUeOptions(options)
    }catch(error){
      console.error("Erreur chargement UE :", error)
      setUeOptions([])
    }
  }

   const totalPages = Math.max(1, Math.ceil(totalItems / pageSize))

   const stats = useMemo(() => {
    return {
      published: courses.filter((c) => c.status === "PUBLISHED").length,
      drafts: courses.filter((c) => c.status === "DRAFT").length,
      totalSources: courses.reduce((sum, c) => sum + c.sourcesCount, 0),
      urgent: courses.filter((c) => c.status === "ARCHIVED").length,
    };
  }, [courses]);

  useEffect(() => {
    void loadUeOptions()
  },[])

  return (
    <>
        <Dialog
      open={Boolean(courseToDelete)}
      onClose={handleCancelDelete}
      maxWidth="xs"
      fullWidth
    >
      <DialogTitle>Supprimer ce cours ?</DialogTitle>

      <DialogContent>
        <Typography variant="body2" color="text.secondary">
          Cette action supprimera le cours :
        </Typography>

        <Typography sx={{ mt: 1 }} fontWeight={800}>
          {courseToDelete?.title}
        </Typography>

        <Typography sx={{ mt: 2 }} variant="body2" color="error">
          Cette action est irréversible.
        </Typography>
      </DialogContent>

      <DialogActions>
        <Button onClick={handleCancelDelete} disabled={deleteLoading}>
          Annuler
        </Button>

        <Button
          color="error"
          variant="contained"
          onClick={handleConfirmDelete}
          disabled={deleteLoading}
        >
          {deleteLoading ? "Suppression..." : "Supprimer"}
        </Button>
      </DialogActions>
    </Dialog>
    <section className="courses-management-page">
      <CoursePageHeader />

      <CourseFilterBar
        filters={filters}
        viewMode={viewMode}
        filterOptions={{
          ueOptions,
          semesterOptions: ["1", "2", "3", "4", "5", "6"],
          statusOptions: ["DRAFT", "PUBLISHED", "ARCHIVED"],
        }}
        onFilterChange={handleFilterChange}
        onViewModeChange={setViewMode}
        onReset={() => {
          setFilters(DEFAULT_FILTER);
          setPage(1);
        }}
      />

      {loading && (
        <p className="courses-management-state">Chargement des cours...</p>
      )}

      {error && !loading && (
        <p className="courses-management-error">{error}</p>
      )}

      {!loading && !error && viewMode === "table" && (
        <CourseTableView
          courses={courses}
          onPublish={handlePublish}
          onArchive={handleArchive}
          onDelete={handleAskDelete}
        />
      )}

      {!loading && !error && viewMode === "card" && (
        <CourseCardView courses={courses} />
      )}

      <CoursePagination
        currentPage={page}
        totalPages={totalPages}
        totalItems={totalItems}
        itemsPerPage={pageSize}
        onPageChange={setPage}
      />

      <CourseStartsRow stats={stats} />
    </section>
    </>
  )
}
