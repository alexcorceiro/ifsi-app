import type { CourseListItem } from "../../types/course.type"
import { useNavigate } from "react-router";
import { getCourseDocModeLabel, getCourseStatusLabel } from "../../types/course-form.types";

import VisibilityIcon from "@mui/icons-material/Visibility";
import EditIcon from "@mui/icons-material/Edit";
import PublishIcon from "@mui/icons-material/Publish";
import ArchiveIcon from "@mui/icons-material/Archive";
import DeleteOutlineIcon from "@mui/icons-material/DeleteOutline";

interface CourseTableRowProps {
  course: CourseListItem;
  onPublish?: (courseId: number) => void;
  onArchive?: (courseId: number) => void;
  onDelete?: (courseId: number) => void;
}

function getStatusLabel(status: string) {
  switch (status) {
    case "PUBLISHED":
      return "Publié";
    case "DRAFT":
      return "Brouillon";
    case "ARCHIVED":
      return "Archivé";
    default:
      return status;
  }
}

function getDocModeLabel(docMode: string){
   switch (docMode) {
    case "CLASSIC":
      return "Classic";
    case "SLIDE":
      return "Slide";
    case "MANUAL":
      return "Manual";
    case "SEMI_MANUAL":
      return "Semi-manual";
    default:
      return docMode;
  }
}

export default function CourseTableRow({ course , onDelete}: CourseTableRowProps) {
    const navigate = useNavigate()

    function gotoDetails() {
    navigate(`/management/courses/${course.id}`);
  }

    function handleEdit() {
    navigate(`/management/courses/${course.id}/edit`);
  }

  function handleDelete() {
    onDelete?.(course.id);
  }

  return (
    <div className="course-table-row">
      <div className="course-table-row__title-block">
        <span className="course-table-row__code">{course.code}</span>
        <strong className="course-table-row__title" onClick={gotoDetails}>{course.title}</strong>
      </div>

      <div className="course-table-row__ue">
        <span className="course-table-row__ue-badge">{course.ueCode}</span>
      </div>

      <div className="course-table-row__doc-mode">
        <span className="course-table-row__doc-icon">
          {course.docMode === "CLASSIC" ? "▤" : "▶"}
        </span>
        <span className="course-table-row__doc-label">{course.docMode}</span>
      </div>

      <div>
        <span className={`course-table-row__status course-table-row__status--${course.status}`}>
          {getStatusLabel(course.status)}
        </span>
      </div>

      <div>{course.sourcesCount}</div>
      <div>{course.sectionsCount}</div>
      <div>{course.updatedAt}</div>

      <div className="course-table-row__actions">
        <button type="button" onClick={gotoDetails}><VisibilityIcon/></button>
        <button type="button"><EditIcon/></button>
        <button type="button" onClick={handleDelete}><DeleteOutlineIcon/></button>
      </div>
    </div>
  );
}
