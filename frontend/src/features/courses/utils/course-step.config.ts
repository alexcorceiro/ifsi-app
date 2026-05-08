import type { CourseCreateStepKey } from "../types/course-form.types";

export const COURSE_CREATE_STEPS: {
  id: number;
  key: CourseCreateStepKey;
  title: string;
  description: string;
}[] = [
  {
    id: 1,
    key: "course-information",
    title: "Course Information",
    description:
      "Define the core identity of the course: title, code, UE code, slug, and descriptions.",
  },
  {
    id: 2,
    key: "source-document",
    title: "Source Document",
    description:
      "Upload the source PDF, define the cover, language, and document mode.",
  },
  {
    id: 3,
    key: "pedagogical-settings",
    title: "Pedagogical Settings",
    description:
      "Configure semester, academic year, ECTS, version, and course sections.",
  },
  {
    id: 4,
    key: "classification-publishing",
    title: "Classification & Publishing",
    description:
      "Set tags, status, and activation rules before publication.",
  },
  {
    id: 5,
    key: "review-confirmation",
    title: "Review & Confirmation",
    description:
      "Review the full payload and confirm the creation of the course.",
  },
];