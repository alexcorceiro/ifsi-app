
import type { CoursesStats} from "../../types/course.type"

interface CourseStatsRowProps {
    stats: CoursesStats
}

export default function CourseStartsRow({stats}: CourseStatsRowProps) {
  return (
    <div className="courses-stats-row">
      <div className="courses-stats-row__card">
        <span className="courses-stats-row__label">Publiés</span>
        <strong className="courses-stats-row__value">{stats.published}</strong>
      </div>

      <div className="courses-stats-row__card">
        <span className="courses-stats-row__label">Brouillons</span>
        <strong className="courses-stats-row__value">{stats.drafts}</strong>
      </div>

      <div className="courses-stats-row__card">
        <span className="courses-stats-row__label">Total sources</span>
        <strong className="courses-stats-row__value">{stats.totalSources}</strong>
      </div>

      <div className="courses-stats-row__card">
        <span className="courses-stats-row__label">À réviser</span>
        <strong className="courses-stats-row__value">{stats.urgent}</strong>
      </div>
    </div>
  )
}
