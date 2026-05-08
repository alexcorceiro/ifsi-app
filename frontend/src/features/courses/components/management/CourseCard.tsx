import { useNavigate } from "react-router";
import type { CourseListItem } from "../../types/course.type"

interface CourseCardProps {
    course: CourseListItem;
}

export default function CourseCard({course} : CourseCardProps) {
    const navigate = useNavigate()

    function gotoDetails(){
        navigate(`/management/courses/${course.id}`);
    }
  return (
    <article className="course-card">
        <div
        className="course-card__cover" onClick={gotoDetails}
        style={{
          backgroundImage: course.coverImage ? `url(${course.coverImage})` : undefined,
        }}
      >
        <span className={`course-card__badge course-card__badge--${course.status}`}>
          {course.status}
        </span>
        <button type="button" className="course-card__bookmark">
          ⌑
        </button>
      </div>
      <div className="course-card__content">
        <h3 className="course-card__title">{course.title}</h3>
        <p className="course-card__description">{course.shortDescription}</p>

        <div className="course-card__tags">
          {course.tags.map((tag) => (
            <span key={tag} className="course-card__tag">
              {tag}
            </span>
          ))}
        </div>

        <button type="button" className="course-card__button" onClick={gotoDetails}>
          Voir le cours 
        </button>
      </div>
    </article>
  )
}
