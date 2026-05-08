
import type { CourseListItem } from "../../types/course.type"
import CourseCard from "./CourseCard"

interface CourseCardViewProps {
    courses: CourseListItem[]
}

export default function CourseCardView({courses}: CourseCardViewProps) {
  return (
    <div className="courses-card-view">
      {courses.map((course) => (
        <CourseCard key={course.id} course={course} /> 
      ))}
    </div>
  )
}
