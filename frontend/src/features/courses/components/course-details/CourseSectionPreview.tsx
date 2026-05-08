import type { CourseDetailSection } from "../../types/course.type";

interface CourseSectionPreviewProps {
  sections: CourseDetailSection[];
  showManageButton?: boolean;
}
export default function CourseSectionPreview({
  sections,
  showManageButton = false,
}: CourseSectionPreviewProps) {
  return (
    <section className="course-details-card">
      <div className="course-details-card__header-row">
        <h2 className="course-details-card__title">Structured Sections</h2>

        {showManageButton && (
          <button type="button" className="course-details-link-button">
            Manage Sections
          </button>
        )}
      </div>

      <div className="course-sections-list">
        {sections.map((section) => (
          <div key={section.id} className="course-section-item">
            <span className="course-section-item__order">
              {String(section.order).padStart(2, "0")}
            </span>

            <div className="course-section-item__content">
              <h3 className="course-section-item__title">{section.title}</h3>
              <p className="course-section-item__description">
                {section.shortDescription}
              </p>
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
