import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  createCourse,
  saveCourseDraft,
} from "../api/courses.api";
import {
  clearCourseCreateDraftFromStorage,
  loadCourseCreateDraftFromStorage,
  saveCourseCreateDraftToStorage,
} from "../utils/course-draft.storage";
import type {
  CourseCreateDraftStorage,
  CourseCreateFormValues,
  CourseCreateNotice,
  CourseCreateSectionForm,
  CourseCreateStepErrors,
  CourseCreateStepKey,
  CourseCreateSubmitState,
} from "../types/course-form.types";
import { COURSE_CREATE_STEPS } from "../utils/course-step.config";

const DEFAULT_VALUES: CourseCreateFormValues = {
  title: "",
  code: "",
  ue_code: "",
  slug: "",
  descriptions: {
    short: "",
    full: "",
  },

  pdf: null,
  cover: null,
  language: "fr",
  doc_mode: "CLASSIC",

  semester: "S1",
  year: "2024-2025",
  ects: 3,
  version: "v1.0",
  sections: [],

  tag_ids: [],
  new_tags: [],
  status: "DRAFT",
  is_active: true,
};


function hydrateDraftToFormValues(
  draft: CourseCreateDraftStorage
): CourseCreateFormValues {
  return {
    ...DEFAULT_VALUES,
    ...draft,
    pdf: null,
    cover: null,
  };
}

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9\s-]/g, "")
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-");
}

function validateStep(
  stepKey: CourseCreateStepKey,
  values: CourseCreateFormValues
): CourseCreateStepErrors {
  const errors: CourseCreateStepErrors = {};

  switch (stepKey) {
    case "course-information":
      if (!values.title.trim()) errors.title = "Le titre du cours est requis.";
      if (!values.code.trim()) errors.code = "Le code du cours est requis.";
      if (!values.ue_code.trim()) errors.ue_code = "Le code UE est requis.";
      if (!values.slug.trim()) errors.slug = "Le slug est requis.";
      if (!values.descriptions.short.trim()) {
        errors.descriptionsShort = "La description courte est requise.";
      }
      if (!values.descriptions.full.trim()) {
        errors.descriptionsFull = "La description complète est requise.";
      }
      break;

    case "source-document":
      if (!values.pdf) errors.pdf = "Le PDF source principal est requis.";
      if (!values.language.trim()) errors.language = "La langue est requise.";
      if (!values.doc_mode) errors.doc_mode = "Le mode documentaire est requis.";
      break;

    case "pedagogical-settings":
      if (!values.semester.trim()) errors.semester = "Le semestre est requis.";
      if (!values.year.trim()) errors.year = "L’année académique est requise.";
      if (values.ects <= 0) errors.ects = "Le nombre d’ECTS doit être supérieur à 0.";
      if (!values.version.trim()) errors.version = "La version est requise.";

      if (values.sections.length > 0) {
        const invalidSection = values.sections.some(
          (section) => !section.title.trim() || !section.description.trim()
        );

        if (invalidSection) {
          errors.sections = "Chaque section doit avoir un titre et une description.";
        }
      }
      break;

    case "classification-publishing":
      if (!values.status) errors.status = "Le statut est requis.";
      if (typeof values.is_active !== "boolean") {
        errors.is_active = "Le statut actif/inactif est requis.";
      }
      break;

    case "review-confirmation":
      break;
  }

  return errors;
}

function validateWholeForm(values: CourseCreateFormValues) {
  return {
    ...validateStep("course-information", values),
    ...validateStep("source-document", values),
    ...validateStep("pedagogical-settings", values),
    ...validateStep("classification-publishing", values),
  };
}


export function useCourseCreateWizard() {
  const navigate = useNavigate();

  const [currentStep, setCurrentStep] = useState(1);
  const [values, setValues] = useState<CourseCreateFormValues>(DEFAULT_VALUES);
  const [errors, setErrors] = useState<CourseCreateStepErrors>({});
  const [submitState, setSubmitState] =
    useState<CourseCreateSubmitState>("idle");
  const [submitMessage, setSubmitMessage] = useState("");
  const [notice, setNotice] = useState<CourseCreateNotice | null>(null);
  const [lastSavedAt, setLastSavedAt] = useState<string | null>(null);

  const totalSteps = COURSE_CREATE_STEPS.length;


  useEffect(() => {
    const savedDraft = loadCourseCreateDraftFromStorage();

    if (!savedDraft) return;

    setValues(hydrateDraftToFormValues(savedDraft));
    setNotice({
      type: "info",
      message:
        "Un brouillon local a été restauré. Les fichiers doivent être réimportés si nécessaire.",
    });
  }, []);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      const savedAt = saveCourseCreateDraftToStorage(values);
      setLastSavedAt(savedAt);
    }, 500);

    return () => window.clearTimeout(timeout);
  }, [values]);

  const currentStepConfig = useMemo(() => {
    return (
      COURSE_CREATE_STEPS.find((step) => step.id === currentStep) ??
      COURSE_CREATE_STEPS[0]
    );
  }, [currentStep]);

  const progress = useMemo(() => {
    return Math.round((currentStep / totalSteps) * 100);
  }, [currentStep, totalSteps]);

   function updateField<K extends keyof CourseCreateFormValues>(
    field: K,
    value: CourseCreateFormValues[K]
  ) {
    setValues((prev) => {
      const next = {
        ...prev,
        [field]: value,
      };

      if (field === "title") {
        next.slug = slugify(String(value));
      }

      return next;
    });

    setErrors((prev) => ({
      ...prev,
      [field]: undefined,
    }));

    if (submitState === "error" || submitState === "success") {
      setSubmitState("idle");
      setSubmitMessage("");
    }
  }

  function updateDescription(
    key:"short" | "full",
    value: string
  ){
    setValues((prev) => ({
      ...prev, 
      descriptions: {
        ...prev.descriptions,
        [key]: value
      },
    }));

    setErrors((prev) => ({
      ...prev,
      descriptionsShort: key === "short" ? undefined : prev.descriptionsShort,
      descriptionsFull: key === "full" ? undefined : prev.descriptionsFull,
    }))
  }

  function nextStep() {
    const nextErrors = validateStep(
      currentStepConfig.key as CourseCreateStepKey,
      values
    );

    setErrors(nextErrors);

    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setCurrentStep((prev) => Math.min(prev + 1, totalSteps));
  }

  function previousStep() {
    setCurrentStep((prev) => Math.max(prev - 1, 1));
  }

  function goToStep(step: number) {
    if (step < 1 || step > totalSteps) return;
    setCurrentStep(step);
  }

    function addTag(tag: string | { id: number; label: string }) {
    setValues((prev) => {
      // CAS 1 : tag venant de l'API (autocomplete)
      if (typeof tag === "object") {
        if (prev.tag_ids.includes(tag.id)) return prev;

        return {
          ...prev,
          tag_ids: [...prev.tag_ids, tag.id],
        };
      }

      // CAS 2 : nouveau tag saisi manuellement
      const normalized = tag.trim().toLowerCase();
      if (!normalized) return prev;

      if (prev.new_tags.includes(normalized)) return prev;

      return {
        ...prev,
        new_tags: [...prev.new_tags, normalized],
      };
    });
  }

  function removeTag(tag: string | { id: number; label: string }) {
    setValues((prev) => {
      // CAS 1 : tag API
      if (typeof tag === "object") {
        return {
          ...prev,
          tag_ids: prev.tag_ids.filter((id) => id !== tag.id),
        };
      }

      // CAS 2 : tag texte
      const normalized = tag.trim().toLowerCase();

      return {
        ...prev,
        new_tags: prev.new_tags.filter((t) => t !== normalized),
      };
    });
  }

  function addSection() {
    const newSection: CourseCreateSectionForm = {
      id:
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random()}`,
      title: "",
      description: "",
      order: values.sections.length + 1,
    };

    setValues((prev) => ({
      ...prev,
      sections: [...prev.sections, newSection],
    }));

    setErrors((prev) => ({
      ...prev,
      sections: undefined,
    }));
  }

  function updateSection(
    sectionId: string,
    patch: Partial<CourseCreateSectionForm>
  ) {
    setValues((prev) => ({
      ...prev,
      sections: prev.sections.map((section) =>
        section.id === sectionId ? { ...section, ...patch } : section
      ),
    }));

    setErrors((prev) => ({
      ...prev,
      sections: undefined,
    }));
  }

  function removeSection(sectionId: string) {
    setValues((prev) => ({
      ...prev,
      sections: prev.sections
        .filter((section) => section.id !== sectionId)
        .map((section, index) => ({
          ...section,
          order: index + 1,
        })),
    }));
  }

  function resetDraft() {
    setValues(DEFAULT_VALUES);
    setErrors({});
    setCurrentStep(1);
    setSubmitState("idle");
    setSubmitMessage("");
    setLastSavedAt(null);
    clearCourseCreateDraftFromStorage();
    setNotice({
      type: "success",
      message: "Le brouillon local a été réinitialisé.",
    });
  }

  const canGoNext = useMemo(() => {
    const nextErrors = validateStep(
      currentStepConfig.key as CourseCreateStepKey,
      values
    );
    return Object.keys(nextErrors).length === 0;
  }, [currentStepConfig.key, values]);

  async function submitDraft() {
    try {
      setSubmitState("saving_draft");
      setSubmitMessage("");

      const result = await saveCourseDraft(values);

      if (!result.success) {
        setSubmitState("error");
        setSubmitMessage(result.message);
        setNotice({ type: "error", message: result.message });
        return;
      }

      saveCourseCreateDraftToStorage(values);
      setSubmitState("success");
      setSubmitMessage(result.message || "Brouillon enregistré avec succès.");
      setNotice({
        type: "success",
        message: result.message || "Brouillon enregistré avec succès.",
      });
    } catch (error) {
      console.error("Erreur lors de l’enregistrement du brouillon :", error);
      const message =
        "Une erreur est survenue pendant l’enregistrement du brouillon.";
      setSubmitState("error");
      setSubmitMessage(message);
      setNotice({ type: "error", message });
    }
  }

  async function submitCreate() {
    const mergedErrors = validateWholeForm(values);
    setErrors(mergedErrors);

    if (Object.keys(mergedErrors).length > 0) {
      const stepMap: Record<string, number> = {
        title: 1,
        code: 1,
        ue_code: 1,
        slug: 1,
        descriptionsShort: 1,
        descriptionsFull: 1,
        pdf: 2,
        language: 2,
        doc_mode: 2,
        semester: 3,
        year: 3,
        ects: 3,
        version: 3,
        sections: 3,
        status: 4,
        is_active: 4,
      };

      const firstErrorKey = Object.keys(mergedErrors)[0];
      const targetStep = stepMap[firstErrorKey] ?? 1;
      setCurrentStep(targetStep);
      setSubmitState("error");
      setSubmitMessage(
        "Le formulaire contient encore des champs invalides."
      );
      setNotice({
        type: "error",
        message: "Le formulaire contient encore des champs invalides.",
      });

      
      return;

      
    }

    try {
      setSubmitState("creating");
      setSubmitMessage("");

      const result = await createCourse(values);

      if (!result.success) {
        setSubmitState("error");
        setSubmitMessage(result.message);
        setNotice({ type: "error", message: result.message });
        return;
      }

      clearCourseCreateDraftFromStorage();
      setSubmitState("success");
      setSubmitMessage(result.message);
      setNotice({ type: "success", message: result.message });

      window.setTimeout(() => {
        if (result.courseId) {
          navigate(`/management/courses/${result.courseId}`);
        } else {
          navigate("/management/courses");
        }
      }, 900);
    } catch (error) {
      console.error("Erreur lors de la création du cours :", error);
      const message =
        "Une erreur est survenue pendant la création du cours.";
      setSubmitState("error");
      setSubmitMessage(message);
      setNotice({ type: "error", message });
    }
  }

  return {
  values,
  errors,
  currentStep,
  totalSteps,
  progress,
  currentStepConfig,
  submitState,
  submitMessage,
  notice,
  lastSavedAt,
  updateField,
  updateDescription,
  nextStep,
  previousStep,
  goToStep,
  addTag,
  removeTag,
  addSection,
  updateSection,
  removeSection,
  resetDraft,
  canGoNext,
  submitDraft,
  submitCreate,
};
}