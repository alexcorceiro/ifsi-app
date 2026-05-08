import { useState } from "react"
import { COURSE_CATEGORY_OPTIONS,COURSE_TAG_SUGGESTIONS } from "../../api/courseCreateOption"
import type { CourseCreateFormValues, CourseCreateStepErrors,  CourseCreateSectionForm } from "../../types/course-form.types"


interface StepPedagogicalSettingsProps {
  values: CourseCreateFormValues;
  errors: CourseCreateStepErrors;
  updateField: <K extends keyof CourseCreateFormValues>(
    field: K,
    value: CourseCreateFormValues[K]
  ) => void;
  addSection: () => void;
  updateSection: (
    sectionId: string,
    patch: Partial<CourseCreateSectionForm>
  ) => void;
  removeSection: (sectionId: string) => void;
}

export default function StepPedagogicalSettings({
 values,
  errors,
  updateField,
  addSection,
  updateSection,
  removeSection,
}: StepPedagogicalSettingsProps) {
    const [tagInput, setTagInput] = useState("");
  return (
    <div className="course-create-grid course-create-grid--2-1">
      <section className="course-create-card">
        <h2 className="course-create-card__title">Pedagogical Settings</h2>

        <div className="course-form-grid course-form-grid--triple">
          <div className="course-form-group">
            <label>Semester</label>
            <select
              value={values.semester}
              onChange={(e) => updateField("semester", e.target.value)}
            >
              <option value="S1">S1</option>
              <option value="S2">S2</option>
              <option value="S3">S3</option>
              <option value="S4">S4</option>
              <option value="S5">S5</option>
              <option value="S6">S6</option>
            </select>
            {errors.semester && (
              <p className="course-field-error">{errors.semester}</p>
            )}
          </div>

          <div className="course-form-group">
          <label>Study Year</label>
          <select
            value={values.year}
            onChange={(e) => updateField("year", e.target.value)}
          >
            <option value="1">1st year</option>
            <option value="2">2nd year</option>
            <option value="3">3rd year</option>
          </select>
          {errors.year && (
            <p className="course-field-error">{errors.year}</p>
          )}
        </div>

          <div className="course-form-group">
            <label>ECTS</label>
            <input
              type="number"
              value={values.ects}
              onChange={(e) => updateField("ects", Number(e.target.value))}
            />
            {errors.ects && (
              <p className="course-field-error">{errors.ects}</p>
            )}
          </div>
        </div>

        <div className="course-form-group">
          <label>Version</label>
          <input
            type="text"
            value={values.version}
            onChange={(e) => updateField("version", e.target.value)}
            placeholder="e.g. 1.0"
          />
          {errors.version && (
            <p className="course-field-error">{errors.version}</p>
          )}
        </div>

        <div className="course-create-card__header-row">
          <h3 className="course-create-card__title">Sections</h3>
          <button
            type="button"
            className="course-create-action-button"
            onClick={addSection}
          >
            + Add Section
          </button>
        </div>

        {errors.sections && (
          <p className="course-field-error course-field-error--block">
            {errors.sections}
          </p>
        )}

        {values.sections.length === 0 ? (
          <div className="course-empty-state">
            <p>No section yet. Add at least one pedagogical section.</p>
          </div>
        ) : (
          <div className="course-section-form-list">
            {values.sections.map((section, index) => (
              <div key={section.id} className="course-section-form-card">
                <div className="course-section-form-card__header">
                  <strong>Section {index + 1}</strong>
                  <button
                    type="button"
                    className="course-section-form-card__remove"
                    onClick={() => removeSection(section.id)}
                  >
                    Remove
                  </button>
                </div>

                <div className="course-form-group">
                  <label>Section Title</label>
                  <input
                    type="text"
                    value={section.title}
                    onChange={(e) =>
                      updateSection(section.id, { title: e.target.value })
                    }
                    placeholder="e.g. Module 01: Introduction"
                  />
                </div>

                <div className="course-form-group">
                  <label>Section Description</label>
                  <textarea
                    rows={3}
                    value={section.description}
                    onChange={(e) =>
                      updateSection(section.id, {
                        description: e.target.value,
                      })
                    }
                    placeholder="Short pedagogical description"
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <aside className="course-create-side-panel">
        <div className="course-create-side-card course-create-side-card--dark">
          <h3>Pedagogical Summary</h3>

          <div className="course-side-stat">
            <span>Semester</span>
            <strong>{values.semester}</strong>
          </div>

          <div className="course-side-stat">
            <span>Year</span>
            <strong>{values.year}</strong>
          </div>

          <div className="course-side-stat">
            <span>ECTS</span>
            <strong>{values.ects}</strong>
          </div>

          <div className="course-side-stat">
            <span>Version</span>
            <strong>{values.version}</strong>
          </div>

          <div className="course-side-stat">
            <span>Sections</span>
            <strong>{values.sections.length}</strong>
          </div>
        </div>
      </aside>
    </div>
  )
}
