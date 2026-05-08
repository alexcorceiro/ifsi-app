import { useNavigate } from "react-router-dom";

interface CourseCreateHeaderProps {
    currentStep: number;
    totalSteps: number;
    title: string;
    description:  string;
}
export default function CourseCreateHeader({currentStep, totalSteps, title, description}:CourseCreateHeaderProps) {
const navigate = useNavigate();

  return (
    <header className="course-create-header">
      <button
        type="button"
        className="course-create-header__back"
        onClick={() => navigate("/management/courses")}
      >
        ← Back to courses
      </button>

      <div className="course-create-header__meta">
        <span className="course-create-header__step-badge">
          Step {currentStep}
        </span>
        <span className="course-create-header__step-total">/ {totalSteps}</span>
      </div>

      <h1 className="course-create-header__title">{title}</h1>
      <p className="course-create-header__description">{description}</p>
    </header>
  )
}
