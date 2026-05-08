import type { CourseDetails } from "../../types/course.type";
import CourseSectionPreview from "./CourseSectionPreview";
import CourseSourcesPreview from "./CourseSourcesPreview";

interface CourseGeneralInfoTabProps {
  course: CourseDetails;
}

export default function CourseGeneralInfoTab({
  course,
}: CourseGeneralInfoTabProps) {
  return (
    <div className="course-general-info-tab">
      <div
        className="course-hero-cover"
        style={{
          backgroundImage: course.coverImage
            ? `url(${course.coverImage})`
            : undefined,
        }}
        aria-label={`Cover image for ${course.title}`}
      />

      <section className="course-details-card">
        <h2 className="course-details-card__title">Course Overview</h2>

        <blockquote className="course-details-card__quote">
          “{course.shortDescription}”
        </blockquote>

        <p className="course-details-card__text">{course.description}</p>
      </section>

      <section className="course-details-card">
        <h2 className="course-details-card__title">Learning Objectives</h2>

        <ul className="course-objectives-list">
          {course.learningObjectives.map((objective, index) => (
            <li
              key={`${index}-${objective}`}
              className="course-objectives-list__item"
            >
              {objective}
            </li>
          ))}
        </ul>
      </section>

      <CourseSectionPreview sections={course.sections} showManageButton />
      <CourseSourcesPreview sources={course.sources} compact />
    </div>
  );
}
