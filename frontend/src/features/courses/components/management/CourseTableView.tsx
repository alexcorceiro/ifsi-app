import type { CourseListItem } from "../../types/course.type"
import CourseTableRow from "./CourseTableRow"

interface CourseTableViewProps {
    courses: CourseListItem[];
  onPublish?: (courseId: number) => void;
  onArchive?: (courseId: number) => void;
  onDelete?: (courseId: number) => void;
}

export default function CourseTableView({
    courses,
  onPublish,
  onArchive,
  onDelete,
}: CourseTableViewProps) {
  if (courses.length === 0) {
    return (
      <div className="courses-table-empty">
        Aucun cours ne correspond aux filtres actuels.
      </div>
    );
  }
  return (
    <div className="courses-table-view">
      <div className="courses-table-view__header">
        <span>Code & titre</span>
        <span>UE</span>
        <span>Doc mode</span>
        <span>Status</span>
        <span>Sources</span>
        <span>Sections</span>
        <span>Updated</span>
        <span>Actions</span>
      </div>
      <div className="courses-table-view__body">
        {courses.map((course) => (
          <CourseTableRow
            key={course.id}
            course={course}
            onPublish={onPublish}
            onArchive={onArchive}
            onDelete={onDelete}
          />
        ))}
      </div>
    </div>
  )
}
