import type { CourseCreateFormValues, CourseCreateStepErrors } from "../../types/course-form.types"
import type { UEItemApi } from "../../api/ue.api";
import Autocomplete from "@mui/material/Autocomplete";
import TextField from "@mui/material/TextField";
import CreateUEModal from "../../store/ue/CreateUEModal";
import { useState } from "react";

interface StepCourseInformationProps {
  values: CourseCreateFormValues;
  errors: CourseCreateStepErrors;
  updateField: <K extends keyof CourseCreateFormValues>(
    field: K,
    value: CourseCreateFormValues[K]
  ) => void;
  updateDescriptions: (key: "short" | "full", value: string) => void;
  ueOptions: UEItemApi[];
  referencesLoading: boolean;
  referencesError: string | null;
}

export default function StepSourceInformation({
  values,
  errors,
  updateField,
  updateDescriptions,
  ueOptions,
  referencesLoading,
  referencesError,
}: StepCourseInformationProps) {
const [openCreateUE, setOpenCreateUE] = useState(false);
const [createdUEs, setCreatedUEs] = useState<UEItemApi[]>([]);

const mergedUEOptions = [...createdUEs, ...ueOptions].filter(
  (ue, index, array) => array.findIndex((item) => item.id === ue.id) === index
);
  return (
    <div className="course-create-grid course-create-grid--2">
      <section className="course-create-card">
        <h2 className="course-create-card__title">Course Information</h2>

        <div className="course-form-group">
          <label>Course Title</label>
          <input
            type="text"
            value={values.title}
            onChange={(e) => updateField("title", e.target.value)}
            placeholder="e.g. Advanced Clinical Pharmacology in Acute Care"
          />
          {errors.title && <p className="course-field-error">{errors.title}</p>}
        </div>

        <div className="course-form-grid">
          <div className="course-form-group">
            <label>Course Code</label>
            <input
              type="text"
              value={values.code}
              onChange={(e) => updateField("code", e.target.value)}
              placeholder="e.g. PHARM-402"
            />
            {errors.code && <p className="course-field-error">{errors.code}</p>}
          </div>

          <div className="course-form-group">
            <div className="course-form-label-row">
              <label>UE</label>

              <button
                type="button"
                className="course-create-action-button"
                onClick={() => setOpenCreateUE(true)}
              >
                + Nouvelle UE
              </button>
            </div>

            <Autocomplete
              options={mergedUEOptions}
              loading={referencesLoading}
              value={mergedUEOptions.find((ue) => ue.code === values.ue_code) ?? null}
              getOptionLabel={(option) => `${option.code} — ${option.title}`}
              isOptionEqualToValue={(option, value) => option.id === value.id}
              noOptionsText="Aucune UE trouvée. Clique sur + Nouvelle UE."
              onChange={(_, selectedUE) => {
                updateField("ue_code", selectedUE?.code ?? "");

                if (selectedUE) {
                  updateField("year", String(selectedUE.year_no));
                  updateField("semester", `S${selectedUE.semester_no}`);
                }
              }}
              renderInput={(params) => (
                <TextField
                  {...params}
                  placeholder="Rechercher une UE..."
                  size="small"
                  error={Boolean(errors.ue_code || referencesError)}
                  helperText={
                    errors.ue_code ||
                    referencesError ||
                    "Sélectionne l’UE de rattachement du cours."
                  }
                />
              )}
            />

            {values.ue_code && (
              <span className="course-field-hint">
                UE sélectionnée : {values.ue_code}. L’année et le semestre sont
                préremplis automatiquement.
              </span>
            )}

            <CreateUEModal
              open={openCreateUE}
              onClose={() => setOpenCreateUE(false)}
              onCreated={(newUE) => {
                setCreatedUEs((prev) => [newUE, ...prev]);
                updateField("ue_code", newUE.code);
                updateField("year", String(newUE.year_no));
                updateField("semester", `S${newUE.semester_no}`);
                setOpenCreateUE(false);
              }}
            />
          </div>
        </div>

        <div className="course-form-group">
          <label>Slug</label>
          <input
            type="text"
            value={values.slug}
            onChange={(e) => updateField("slug", e.target.value)}
            placeholder="advanced-clinical-pharmacology-acute-care"
          />
          {errors.slug && <p className="course-field-error">{errors.slug}</p>}
        </div>

        <div className="course-form-group">
          <label>Short Description</label>
          <textarea
            rows={3}
            value={values.descriptions.short}
            onChange={(e) => updateDescriptions("short", e.target.value)}
            placeholder="Short summary used in cards, lists and quick previews"
          />
          {errors.descriptionsShort && (
            <p className="course-field-error">{errors.descriptionsShort}</p>
          )}
        </div>

        <div className="course-form-group">
          <label>Full Description</label>
          <textarea
            rows={7}
            value={values.descriptions.full}
            onChange={(e) => updateDescriptions("full", e.target.value)}
            placeholder="Complete pedagogical and academic description of the course"
          />
          {errors.descriptionsFull && (
            <p className="course-field-error">{errors.descriptionsFull}</p>
          )}
        </div>
      </section>

      <aside className="course-create-side-panel">
        <div className="course-create-side-card">
          <h3>Identity Preview</h3>

          <div className="course-side-stat">
            <span>Title</span>
            <strong>{values.title || "Untitled course"}</strong>
          </div>

          <div className="course-side-stat">
            <span>Code</span>
            <strong>{values.code || "—"}</strong>
          </div>

          <div className="course-side-stat">
            <span>UE Code</span>
            <strong>{values.ue_code || "—"}</strong>
          </div>

          <div className="course-side-stat">
            <span>Slug</span>
            <strong>{values.slug || "—"}</strong>
          </div>
        </div>
      </aside>
    </div>
  )
}
