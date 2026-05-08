import { useCourseCreateWizard } from "../../hooks/useCourseCreateWizard"
import CourseCreateHeader from "./CourseCreateHeader"
import CourseCreateStepper from "./CourseCreateStepper"
import CourseCreateFooter from "./CourseCreateFooter"
import CourseCreateNotice from "./CourseCreateNotice"
import StepSourceInformation from "./StepSourceInformation"
import StepSourceDocument from "./StepSourceDocument"
import StepPedagogicalSettings from "./StepPedagogicalSettings"
import StepClassificationPublishing from "./StepClassificationPublishing"
import StepReviewConfirmation from "./StepReviewConfirmation"
import { useCourseCreateReferences } from "../../hooks/useCourseCreateReferences"

export default function CourseCreateWizard() {
    const wizard = useCourseCreateWizard();
    const references = useCourseCreateReferences();

    function renderStep(){
         switch (wizard.currentStepConfig.key) {
          case "course-information":
            return (
              <StepSourceInformation
                values={wizard.values}
                errors={wizard.errors}
                updateField={wizard.updateField}
                updateDescriptions={wizard.updateDescription}
                ueOptions={references.ueOptions}
                referencesLoading={references.loading}
                referencesError={references.error}
              />
            );

          case "source-document":
            return (
              <StepSourceDocument
                values={wizard.values}
                errors={wizard.errors}
                updateField={wizard.updateField}
              />
            );

          case "pedagogical-settings":
            return (
              <StepPedagogicalSettings
                values={wizard.values}
                errors={wizard.errors}
                updateField={wizard.updateField}
                addSection={wizard.addSection}
                updateSection={wizard.updateSection}
                removeSection={wizard.removeSection}
              />
            );

          case "classification-publishing":
            return (
              <StepClassificationPublishing
               values={wizard.values}
                errors={wizard.errors}
                updateField={wizard.updateField}
                tagOptions={references.tagOptions}
                referencesLoading={references.loading}
                referencesError={references.error}
              />
            );

          case "review-confirmation":
            return <StepReviewConfirmation values={wizard.values} />;

          default:
            return null;
        }
    }
  return (
    <section className="course-create-page">
      <CourseCreateHeader
        currentStep={wizard.currentStep}
        totalSteps={wizard.totalSteps}
        title={wizard.currentStepConfig.title}
        description={wizard.currentStepConfig.description}
        />

      <CourseCreateStepper
      currentStep={wizard.currentStep}
        totalSteps={wizard.totalSteps}
        progress={wizard.progress}
        goToStep={wizard.goToStep}
      />

      <CourseCreateNotice notice={wizard.notice} />

      {wizard.submitMessage && (
        <div
          className={`course-create-feedback course-create-feedback--${wizard.submitState}`}
        >
          {wizard.submitMessage}
        </div>
      )}

      <div className="course-create-page__content">{renderStep()}</div>
      
      <CourseCreateFooter
        currentStep={wizard.currentStep}
        totalSteps={wizard.totalSteps}
        canGoNext={wizard.canGoNext}
        submitState={wizard.submitState}
        onBack={wizard.previousStep}
        onNext={wizard.nextStep}
        onSaveDraft={wizard.submitDraft}
        onCreate={wizard.submitCreate}
        onResetDraft={wizard.resetDraft}
      />

    </section>
  )
}
