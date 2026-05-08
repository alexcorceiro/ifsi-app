import type { CourseCreateFormValues, CourseCreateStepErrors} from "../../types/course-form.types"
import { COURSE_STATUS_OPTIONS } from "../../types/course-form.types";
import type { CourseTagItemApi } from "../../types/course-form.types";
import Autocomplete from "@mui/material/Autocomplete";
import TextField from "@mui/material/TextField";
import Chip from "@mui/material/Chip";

interface StepClassificationPublishingProps {
  values: CourseCreateFormValues;
  errors: CourseCreateStepErrors;
  updateField: <K extends keyof CourseCreateFormValues>(
    field: K,
    value: CourseCreateFormValues[K]
  ) => void;
  tagOptions: CourseTagItemApi[];
  referencesLoading: boolean;
  referencesError: string | null;
}

export default function StepClassificationPublishing({
  values,
  errors,
  updateField,
  tagOptions,
  referencesLoading,
  referencesError,
}: StepClassificationPublishingProps) {

  return (
     <div className="course-create-grid course-create-grid--2">
      <section className="course-create-card">
        <h2 className="course-create-card__title">
          Classification & Publishing
        </h2>

        <div className="course-form-group">
          <label>Tags</label>

          {referencesError && (
            <p className="course-field-error">{referencesError}</p>
          )}


          <Autocomplete
            multiple
            freeSolo
            options={tagOptions}
            loading={referencesLoading}
            getOptionLabel={(option) =>
              typeof option === "string" ? option : option.label
            }
            value={[
              ...tagOptions.filter((tag) => values.tag_ids.includes(tag.id)),
              ...values.new_tags,
            ]}
            onChange={(_, selectedValues) => {
              const selectedIds: number[] = [];
              const newLabels: string[] = [];

              selectedValues.forEach((item) => {
                if (typeof item === "string") {
                  const clean = item.trim();
                  if (clean) newLabels.push(clean);
                } else {
                  selectedIds.push(item.id);
                }
              });

              updateField("tag_ids", selectedIds);
              updateField("new_tags", newLabels);
            }}
            renderTags={(value, getTagProps) =>
              value.map((option, index) => {
                const label = typeof option === "string" ? option : option.label;

                return (
                  <Chip
                    {...getTagProps({ index })}
                    key={label}
                    label={label}
                    size="small"
                  />
                );
              })
            }
            renderInput={(params) => (
              <TextField
                {...params}
                label="Tags"
                placeholder="Rechercher ou créer un tag"
                size="small"
                helperText="Sélectionne un tag existant ou écris un nouveau tag."
              />
            )}
          />

        </div>

        <div className="course-form-grid">
          <div className="course-form-group">
            <label>Status</label>
            <select
              value={values.status}
              onChange={(e) =>
                updateField(
                  "status",
                  e.target.value as CourseCreateFormValues["status"]
                )
              }
            >
              {COURSE_STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <span className="course-field-hint">
                Draft = brouillon, Published = visible, Archived = conservé mais retiré.
              </span>
            {errors.status && (
              <p className="course-field-error">{errors.status}</p>
            )}
          </div>

          <div className="course-form-group">
            <label>Is Active</label>
            <div className="course-toggle-group">
              <button
                type="button"
                className={values.is_active ? "is-active" : ""}
                onClick={() => updateField("is_active", true)}
              >
                Active
              </button>
              <button
                type="button"
                className={!values.is_active ? "is-active" : ""}
                onClick={() => updateField("is_active", false)}
              >
                Inactive
              </button>
              <span className="course-field-hint">
                Un cours actif peut être affiché dans les espaces étudiants selon son statut.
              </span>
            </div>
            {errors.is_active && (
              <p className="course-field-error">{errors.is_active}</p>
            )}
          </div>
        </div>
      </section>

      <aside className="course-create-side-panel">
        <div className="course-create-side-card">
          <h3>Publishing Summary</h3>

          <div className="course-side-stat">
            <span>Status</span>
            <strong>{values.status}</strong>
          </div>

          <div className="course-side-stat">
            <span>Active</span>
            <strong>{values.is_active ? "Yes" : "No"}</strong>
          </div>

          <div className="course-side-stat">
            <span>Tags</span>
            <strong>{values.tag_ids.length + values.new_tags.length}</strong>
          </div>
        </div>
      </aside>
    </div>
  )
}
