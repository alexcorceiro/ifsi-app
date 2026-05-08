import { useNavigate } from "react-router"
import type { CourseDetails } from "../../types/course.type"
import { getCourseStatusLabel, getCourseDocModeLabel } from "../../types/course-form.types";

interface CourseDetailsHeaderProps {
  course : CourseDetails; 
}

function getStatusLabel(status: CourseDetails["status"]){
  switch (status) {
    case "published":
      return "Published";
    case "draft":
      return "Draft";
    case "urgent":
      return "Urgent";
    default:
      return status;
  }
}

export default function CourseDetailsHeader({course,}: CourseDetailsHeaderProps) {
  const navigate = useNavigate()
  return (
    <header className="course-details-header">
      <button className="course-details-header__back" type="button" onClick={() => navigate("/management/courses")}>
        Retour 
      </button>
     <div className="course-details-header__top">
        <div className="course-details-header__identity">
          <div className="course-details-header__badges">
            <span className="course-details-badge">{course.code}</span>
            <span className="course-details-badge">{course.ueCode}</span>

            <span
              className={`course-details-badge course-details-badge--${course.status}`}
            >
              {getCourseStatusLabel(course.status)}
              {getCourseDocModeLabel(course.docMode)}
            </span>

            <span className="course-details-badge course-details-badge--doc">
              {course.docMode}
            </span>
          </div>

          <h1 className="course-details-header__title">{course.title}</h1>
        </div>

        <div className="course-details-header__actions">
          <button
            type="button"
            className="course-details-header__action course-details-header__action--secondary"
          >
            Archive
          </button>

          <button
            type="button"
            className="course-details-header__action course-details-header__action--primary"
          >
            ✎ Edit
          </button>

          <button
            type="button"
            className="course-details-header__action course-details-header__action--icon"
          >
            ⋮
          </button>
        </div>
      </div>
    </header>
  )
}
