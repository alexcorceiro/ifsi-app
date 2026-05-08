import type { CourseCreateFormValues } from "../../types/course-form.types"
import { getCourseDocModeLabel , getCourseStatusLabel } from "../../types/course-form.types";

interface StepReviewConfirmationProps {
  values: CourseCreateFormValues;
}

export default function StepReviewConfirmation({ values }: StepReviewConfirmationProps) {
  return (
     <div className="course-create-grid course-create-grid--review">
      <section className="course-create-card">
        <h2 className="course-create-card__title">Review & Confirmation</h2>

        <div className="course-review-hero">
          <div className="course-review-hero__cover">
            {values.cover ? (
              <img
                src={URL.createObjectURL(values.cover)}
                alt="Review cover"
                className="course-review-hero__image"
              />
            ) : (
              <div className="course-review-hero__placeholder">No cover</div>
            )}
          </div>

          <div className="course-review-hero__content">
            <h3>{values.title || "Untitled course"}</h3>
            <p>{values.descriptions.short || "No short description yet."}</p>

            <div className="course-review-meta">
              <span>{values.code || "No code"}</span>
              <span>{values.ue_code || "No UE code"}</span>
              <span>{values.semester}</span>
              <span>{values.year}</span>
              <span>{values.ects} ECTS</span>
              <span>{getCourseStatusLabel(values.status)}</span>
              <span>{getCourseDocModeLabel(values.doc_mode)}</span>
            </div>
          </div>
        </div>

        <div className="course-review-summary">
          <div className="course-review-summary__item">
            <span>Slug</span>
            <strong>{values.slug || "—"}</strong>
          </div>
          <div className="course-review-summary__item">
            <span>Language</span>
            <strong>{values.language || "—"}</strong>
          </div>
          <div className="course-review-summary__item">
            <span>Version</span>
            <strong>{values.version || "—"}</strong>
          </div>
        </div>
      </section>

      <section className="course-create-card">
        <h2 className="course-create-card__title">Descriptions</h2>

        <div className="course-review-block">
          <span className="course-review-label">Short Description</span>
          <p className="course-review-description">
            {values.descriptions.short || "No short description."}
          </p>
        </div>

        <div className="course-review-block">
          <span className="course-review-label">Full Description</span>
          <p className="course-review-description">
            {values.descriptions.full || "No full description."}
          </p>
        </div>
      </section>

      <section className="course-create-card">
        <h2 className="course-create-card__title">Sections</h2>

        <ul className="course-review-list">
          {values.sections.length > 0 ? (
            values.sections.map((section) => (
              <li key={section.id}>
                <strong>{section.title || "Untitled section"}</strong>
                {section.description ? ` — ${section.description}` : ""}
              </li>
            ))
          ) : (
            <li>No section created yet.</li>
          )}
        </ul>
      </section>

      <section className="course-create-card">
        <h2 className="course-create-card__title">Assets & Publishing</h2>

        <div className="course-review-asset-list">
          <div className="course-review-asset">
            <div>
              <strong>{values.pdf?.name || "No PDF uploaded"}</strong>
              <span>Primary source document</span>
            </div>
            <strong className="course-review-asset__status">
              {values.pdf ? "Verified" : "Missing"}
            </strong>
          </div>
        </div>

        <div className="course-tag-list">
          {values.tag_ids.length === 0 && values.new_tags.length === 0 ? (
            <p className="course-review-empty">No tags selected.</p>
          ) : (
            <>
              {values.tag_ids.map((id) => (
                <span key={`tag-id-${id}`} className="course-tag-pill">
                  Tag #{id}
                </span>
              ))}

              {values.new_tags.map((tag) => (
                <span key={`new-tag-${tag}`} className="course-tag-pill">
                  {tag}
                </span>
              ))}
            </>
          )}
        </div>

        <div className="course-review-summary" style={{ marginTop: 16 }}>
          <div className="course-review-summary__item">
            <span>Status</span>
            <strong>{getCourseStatusLabel(values.status)}</strong>
          </div>
          <div className="course-review-summary__item">
            <span>Active</span>
            <strong>{values.is_active ? "Yes" : "No"}</strong>
          </div>
          <div className="course-review-summary__item">
            <span>Doc Mode</span>
            <strong>{getCourseDocModeLabel(values.doc_mode)}</strong>
          </div>
        </div>
      </section>
    </div>
  )
}
