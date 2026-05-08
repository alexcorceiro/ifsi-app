import type { CourseDetails } from "../../types/course.type";

interface CourseMetadataSidebarProps {
  course: CourseDetails;
}

export default function CourseMetadataSiderBar({
  course,
}: CourseMetadataSidebarProps) {
  return (
    <div className="course-metadata-sidebar">
      <section className="course-sidebar-card">
        <h2 className="course-sidebar-card__title">Institutional Metadata</h2>

        <div className="course-metadata-list">
          <div className="course-metadata-item">
            <span className="course-metadata-item__label">Year</span>
            <span className="course-metadata-item__value">{course.academicYear}</span>
          </div>

          <div className="course-metadata-item">
            <span className="course-metadata-item__label">Semester</span>
            <span className="course-metadata-item__value">{course.semester}</span>
          </div>

          <div className="course-metadata-item">
            <span className="course-metadata-item__label">Instructor</span>
            <span className="course-metadata-item__value">{course.instructorName}</span>
          </div>

          <div className="course-metadata-item">
            <span className="course-metadata-item__label">ECTS Credits</span>
            <span className="course-metadata-item__value">{course.credits} credits</span>
          </div>

          <div className="course-metadata-item">
            <span className="course-metadata-item__label">Volume</span>
            <span className="course-metadata-item__value">
              {course.estimatedHours} Hours
            </span>
          </div>
        </div>
      </section>

      <section className="course-sidebar-card">
        <h2 className="course-sidebar-card__title">Version History</h2>

        <div className="course-version-list">
          {course.versions.map((version) => (
            <div
              key={version.id}
              className={`course-version-item ${
                version.status === "current"
                  ? "course-version-item--current"
                  : ""
              }`}
            >
              <strong className="course-version-item__label">
                {version.label}
              </strong>
              <span className="course-version-item__meta">
                {version.updatedAt}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}