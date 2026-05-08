import type { CoursesViewMode } from "../../types/course.type";


interface CoursesViewSwitchProps {
    value: CoursesViewMode;
    onChange: (mode: CoursesViewMode) => void;
}

export default function CourseViewSwitch({
  value,
  onChange,
}: CoursesViewSwitchProps) {
  return (
    <div className="courses-view-switch">
      <button
        type="button"
        className={`courses-view-switch__button ${
          value === "table" ? "courses-view-switch__button--active" : ""
        }`}
        onClick={() => onChange("table")}
        aria-label="Afficher en mode tableau"
      >
        ☰
      </button>

      <button
        type="button"
        className={`courses-view-switch__button ${
          value === "card" ? "courses-view-switch__button--active" : ""
        }`}
        onClick={() => onChange("card")}
        aria-label="Afficher en mode cartes"
      >
        ▣
      </button>
    </div>
  );
}