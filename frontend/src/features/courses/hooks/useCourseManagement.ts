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
    const [currentPage, setCurentPage ] = useState(1);
}
