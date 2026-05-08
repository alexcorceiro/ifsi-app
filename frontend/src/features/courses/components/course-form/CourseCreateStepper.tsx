interface CourseCreateStepperProps {
    currentStep: number;
    totalSteps: number;
    progress: number;
    goToStep: (step: number) => void
}

export default function CourseCreateStepper({currentStep, totalSteps, progress, goToStep}:CourseCreateStepperProps) {

  return (
    <div className="course-create-stepper">
      <div className="course-create-stepper__track">
        <div
          className="course-create-stepper__progress"
          style={{ width: `${progress}%` }}
        />
      </div>

      <div className="course-create-stepper__dots">
        {Array.from({ length: totalSteps }).map((_, index) => {
          const step = index + 1;

          return (
            <button
              key={step}
              type="button"
              className={`course-create-stepper__dot ${
                step === currentStep ? "course-create-stepper__dot--active" : ""
              }`}
              onClick={() => goToStep(step)}
              aria-label={`Go to step ${step}`}
            />
          );
        })}
      </div>
    </div>
  )
}
