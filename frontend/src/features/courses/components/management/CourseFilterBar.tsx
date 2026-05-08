import CourseViewSwitch from "./CourseViewSwitch";
import type { CoursesFilters, CoursesViewMode , CourseFilterUEOption} from "../../types/course.type"; 

interface CoursesFiltersBarProps {
  filters: CoursesFilters;
  viewMode: CoursesViewMode;
  filterOptions?: {
    ueOptions?: CourseFilterUEOption[];
    semesterOptions?: string[];
    statusOptions?: string[];
  };
  onFilterChange: <K extends keyof CoursesFilters>(
    key: K,
    value: CoursesFilters[K]
  ) => void;
  onViewModeChange: (mode: CoursesViewMode) => void;
  onReset: () => void;
}

function getStatusLabel(status: string): string {
  switch (status) {
    case "DRAFT":
      return "Brouillon";
    case "PUBLISHED":
      return "Publié";
    case "ARCHIVED":
      return "Archivé";
    default:
      return status;
  }
}

export default function CoursesFiltersBar({
  filters,
  viewMode,
  filterOptions,
  onFilterChange,
  onViewModeChange,
  onReset,
}: CoursesFiltersBarProps) {
  const ueOptions = filterOptions?.ueOptions ?? [];
  const semesterOptions = filterOptions?.semesterOptions ?? [];
  const statusOptions = filterOptions?.statusOptions ?? [];

  return (
    <div className="courses-filters-bar">
      <div className="courses-filters-bar__field">
        <label>Recherche de titre</label>
        <input
          type="text"
          placeholder="Titre, code ou UE..."
          value={filters.search}
          onChange={(e) => onFilterChange("search", e.target.value)}
        />
      </div>

      <div className="courses-filters-bar__field">
        <label>Unité d’enseignement</label>
        <select
          value={filters.ue}
          onChange={(e) => onFilterChange("ue", e.target.value)}
        >
          <option value="all">Toutes les UE</option>

          {ueOptions.map((ue) => (
            <option key={ue.id} value={String(ue.id)}>
              {ue.code} — {ue.title}
            </option>
          ))}
        </select>
      </div>

      <div className="courses-filters-bar__field">
        <label>Statut</label>
        <select
          value={filters.status}
          onChange={(e) =>
            onFilterChange("status", e.target.value as CoursesFilters["status"])
          }
        >
          <option value="all">Tous</option>

          {statusOptions.map((status) => (
            <option key={status} value={status}>
              {getStatusLabel(status)}
            </option>
          ))}
        </select>
      </div>

      <div className="courses-filters-bar__field">
        <label>Semestre</label>
        <select
          value={filters.semester}
          onChange={(e) => onFilterChange("semester", e.target.value)}
        >
          <option value="all">Tous</option>
          {semesterOptions.map((semester) => (
            <option key={semester} value={semester}>
              Semestre {semester}
            </option>
          ))}
        </select>
      </div>

      <div className="courses-filters-bar__field courses-filters-bar__field--doc">
        <label>Mode doc</label>
        <CourseViewSwitch  value={viewMode} onChange={onViewModeChange} />
      </div>

      <button
        type="button"
        className="courses-filters-bar__reset"
        onClick={onReset}
      >
        Reset
      </button>
    </div>
  );
}
