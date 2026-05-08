import type { CourseSourcePreview } from "../../types/course.type";

interface CourseSourcesPreviewProps {
  sources: CourseSourcePreview[];
  compact?: boolean;
}
export default function CourseSourcesPreview({
  sources,
  compact = false,
}: CourseSourcesPreviewProps) {
  return (
    <section className="course-details-card">
      <h2 className="course-details-card__title">
        {compact ? "Sources Preview" : "Sources"}
      </h2>

      <div className="course-sources-list">
        {sources.map((source) => (
          <div key={source.id} className="course-source-item">
            <div className="course-source-item__main">
              <strong className="course-source-item__name">{source.name}</strong>
              <span className="course-source-item__meta">
                {source.type.toUpperCase()}
                {source.sizeLabel ? ` • ${source.sizeLabel}` : ""}
              </span>
            </div>

            <button type="button" className="course-source-item__button">
              View
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
