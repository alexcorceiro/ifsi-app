import type { CourseCreateFormValues , CourseCreateStepErrors } from "../../types/course-form.types"
import { COURSE_DOC_MODE_OPTIONS } from "../../types/course-form.types";

interface StepSourceDocumentProps {
  values: CourseCreateFormValues;
  errors: CourseCreateStepErrors;
  updateField: <K extends keyof CourseCreateFormValues>(
    field: K,
    value: CourseCreateFormValues[K]
  ) => void;
}

export default function StepSourceDocument({
  values,
  errors,
  updateField,
}: StepSourceDocumentProps) {
   return (
    <div className="course-create-grid course-create-grid--2">
      <section className="course-create-card">
        <h2 className="course-create-card__title">Source Document</h2>

        <label className="course-upload-box">
          <input
            type="file"
            accept="application/pdf"
            className="course-upload-box__input"
            onChange={(e) => updateField("pdf", e.target.files?.[0] ?? null)}
          />
          <div className="course-upload-box__content">
            <strong>{values.pdf ? values.pdf.name : "Upload the source PDF"}</strong>
            <span>
              Main source document used to initialize and structure the course.
            </span>
            {values.pdf && (
            <button
              type="button"
              className="course-upload-remove"
              onClick={() => updateField("pdf", null)}
              aria-label="Retirer le PDF"
            >
              ×
            </button>
          )}
          </div>
        </label>
        {errors.pdf && <p className="course-field-error">{errors.pdf}</p>}

        <div className="course-form-group">
          <label>Cover Image</label>
          <label className="course-inline-upload">
            {values.cover && (
              <button
                type="button"
                className="course-upload-remove"
                onClick={() => updateField("cover", null)}
                aria-label="Retirer la cover"
              >
                ×
              </button>
            )}
            <input
              type="file"
              accept="image/*"
              className="course-inline-upload__input"
              onChange={(e) => updateField("cover", e.target.files?.[0] ?? null)}
            />
            <span>{values.cover ? values.cover.name : "Upload custom cover"}</span>
          </label>
        </div>

        <div className="course-form-grid">
          <div className="course-form-group">
            <label>Language</label>
            <select
              value={values.language}
              onChange={(e) => updateField("language", e.target.value)}
            >
              <option value="fr">French</option>
              <option value="en">English</option>
              <option value="es">Spanish</option>
            </select>
            {errors.language && (
              <p className="course-field-error">{errors.language}</p>
            )}
          </div>

          <div className="course-form-group">
            <label>Document Mode</label>
            <select
              value={values.doc_mode}
              onChange={(e) =>
                updateField(
                  "doc_mode",
                  e.target.value as CourseCreateFormValues["doc_mode"]
                )
              }
            >
              {COURSE_DOC_MODE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <span className="course-field-hint">
              Définit comment le PDF sera interprété : cours classique, slides ou traitement manuel.
            </span>

            {values.doc_mode === "SLIDE" && (
              <div className="course-slide-mode-panel">
                <h3>Slide mode</h3>
                <p>
                  Le PDF sera traité comme un support de slides. Tu pourras associer ou vérifier
                  les images importantes liées aux pages du document.
                </p>

                <div className="course-form-group">
                  <label>Politique des images</label>
                  <select>
                    <option value="AUTO">Détection automatique</option>
                    <option value="MANUAL">Ajout manuel des images</option>
                  </select>
                  <span className="course-field-hint">
                    En manuel, tu pourras préciser les images importantes associées aux pages du PDF.
                  </span>
                </div>
              </div>
            )}
            {errors.doc_mode && (
              <p className="course-field-error">{errors.doc_mode}</p>
            )}
          </div>
        </div>
      </section>

      <section className="course-create-card">
        <h2 className="course-create-card__title">Document Preview</h2>

        <div className="course-cover-preview">
          {values.cover ? (
            <img
              src={URL.createObjectURL(values.cover)}
              alt="Course cover preview"
              className="course-cover-preview__image"
            />
          ) : (
            <div className="course-cover-preview__placeholder">
              No cover uploaded
            </div>
          )}
        </div>

        {values.pdf && (
          <div className="course-pdf-preview">
            <iframe
              src={URL.createObjectURL(values.pdf)}
              title="PDF preview"
              className="course-pdf-preview__frame"
            />
          </div>
        )}

        <div className="course-side-stat">
          <span>PDF</span>
          <strong>{values.pdf?.name || "Not uploaded"}</strong>
        </div>

        <div className="course-side-stat">
          <span>Language</span>
          <strong>{values.language || "—"}</strong>
        </div>

        <div className="course-side-stat">
          <span>Doc Mode</span>
          <strong>{values.doc_mode}</strong>
        </div>
      </section>
    </div>
  );
}
