// src/features/courses/hooks/useCourseDetails.ts

import { useMemo, useState } from "react";
import { MOCK_COURSE_DETAILS } from "../api/mockCourseDetail";
import type { CourseDetailsTabKey } from "../types/course.type";

export function useCourseDetails(courseId?: string) {
  const [activeTab, setActiveTab] = useState<CourseDetailsTabKey>("general");

  const course = useMemo(() => {
    if (!courseId) return null;

    const numericId = Number(courseId);
    if (Number.isNaN(numericId)) return null;

    return MOCK_COURSE_DETAILS.find((item) => item.id === numericId) ?? null;
  }, [courseId]);

  return {
    course,
    activeTab,
    setActiveTab,
    isLoading: false,
    error: courseId && !course ? "Cours introuvable." : null,
  };
}