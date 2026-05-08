import {useMemo, useState } from "react";
import { MOCK_COURSES } from "../api/mockCourse";
import type {
    CourseListItem, 
    CoursesFilters,
    CoursesStats,
    CoursesViewMode,
} from "../types/course.type"

const ITEMS_PER_PAGE = 4; 

const DEFAULT_FILTERS: CoursesFilters = {
    search: "",
    ue: "all", 
    status: "all",
    semester: "all"
};

export function useCourseManagement(){
    const [viewMode, setViewMode] = useState<CoursesViewMode>("table")
    const [filters, setFilters] = useState<CoursesFilters>(DEFAULT_FILTERS)
    const [currentPage, setCurrentPage ] = useState(1);

    const allCourses = MOCK_COURSES;

    const filterOptions = useMemo(() => {
        const ueOptions = Array.from(new Set(allCourses.map((course) => course.ueCode)));
        const semesterOptions = Array.from(
            new Set(allCourses.map((course) => String(course.semester)))
        ).sort();

        return{
            ueOptions,
            semesterOptions,
            satusOptions: ["draft", "published","urgent"]
        }
    }, [allCourses])

    const filteredCourses = useMemo(() =>  {
        return allCourses.filter((course) => {
           const matchesSearch =
        !filters.search ||
        course.title.toLowerCase().includes(filters.search.toLowerCase()) ||
        course.code.toLowerCase().includes(filters.search.toLowerCase()) ||
        course.ueCode.toLowerCase().includes(filters.search.toLowerCase());

      const matchesUe = filters.ue === "all" || course.ueCode === filters.ue;
      const matchesStatus =
        filters.status === "all" || course.status === filters.status;
      const matchesSemester =
        filters.semester === "all" ||
        String(course.semester) === filters.semester;

      return matchesSearch && matchesUe && matchesStatus && matchesSemester; 
        })
    },[allCourses, filters])

    const totalPages = Math.max(1, Math.ceil(filteredCourses.length / ITEMS_PER_PAGE));

    const paginatedCourses = useMemo(() => {
    const start = (currentPage - 1) * ITEMS_PER_PAGE;
    const end = start + ITEMS_PER_PAGE;
    return filteredCourses.slice(start, end);
  }, [filteredCourses, currentPage]);

  const stats: CoursesStats = useMemo(() => {
    return {
      published: allCourses.filter((course) => course.status === "published").length,
      drafts: allCourses.filter((course) => course.status === "draft").length,
      urgent: allCourses.filter((course) => course.status === "urgent").length,
      totalSources: allCourses.reduce(
        (total, course) => total + course.sourcesCount,
        0
      ),
    };
  }, [allCourses]);

  function updateFilter<K extends keyof CoursesFilters>(
    key: K,
    value: CoursesFilters[K]
  ) {
    setFilters((prev) => ({
      ...prev,
      [key]: value,
    }));
    setCurrentPage(1);
  }

  function resetFilters() {
    setFilters(DEFAULT_FILTERS);
    setCurrentPage(1);
  }

  function changeViewMode(mode: CoursesViewMode) {
    setViewMode(mode);
  }

  function goToPage(page: number) {
    if (page < 1 || page > totalPages) return;
    setCurrentPage(page);
  }

  return {
    viewMode,
    filters,
    currentPage,
    totalPages,
    paginatedCourses,
    filteredCoursesCount: filteredCourses.length,
    stats,
    filterOptions,
    updateFilter,
    resetFilters,
    changeViewMode,
    goToPage,
  };
}
