
import type { CourseCreateSubmitState } from "../../types/course-form.types";

interface CourseCreateFooterProps {
  currentStep: number;
  totalSteps: number;
  canGoNext: boolean;
  submitState: CourseCreateSubmitState;
  onBack: () => void;
  onNext: () => void;
  onSaveDraft: () => void;
  onCreate: () => void;
  onResetDraft: () => void;
}

export default function CourseCreateFooter({
  currentStep,
  totalSteps,
  canGoNext,
  submitState,
  onBack,
  onNext,
  onSaveDraft,
  onCreate,
  onResetDraft,
}: CourseCreateFooterProps) {
  const isLastStep = currentStep === totalSteps;
  const isFirstStep = currentStep === 1;
  const isBusy = submitState === "saving_draft" || submitState === "creating";

  return (
    <footer className="course-create-footer">
      <div className="course-create-footer__left">
        <button
          type="button"
          className="course-create-footer__ghost"
          onClick={onBack}
          disabled={isFirstStep || isBusy}
        >
          Back
        </button>

        <button
          type="button"
          className="course-create-footer__ghost"
          onClick={onSaveDraft}
          disabled={isBusy}
        >
          {submitState === "saving_draft" ? "Saving..." : "Save Draft"}
        </button>

        <button
          type="button"
          className="course-create-footer__ghost course-create-footer__danger"
          onClick={onResetDraft}
          disabled={isBusy}
        >
          Reset Draft
        </button>
      </div>

      <div className="course-create-footer__right">
        {!isLastStep ? (
          <button
            type="button"
            className="course-create-footer__primary"
            onClick={onNext}
            disabled={!canGoNext || isBusy}
          >
            Next
          </button>
        ) : (
          <button
            type="button"
            className="course-create-footer__primary"
            onClick={onCreate}
            disabled={isBusy}
          >
            {submitState === "creating"
              ? "Creating..."
              : "Final Publish / Create Course"}
          </button>
        )}
      </div>
    </footer>
  );
}