import type { CourseCreateNotice } from "../../types/course-form.types";

interface CourseCreateNoticePorps {
    notice: CourseCreateNotice | null
}

export default function CourseCreateNotice ({
    notice,
}: CourseCreateNoticePorps){
    if(!notice)return null;

    return(
        <div className={`course-create-notice course-create-notice--${notice.type}`}>
                {notice.message}
        </div>
    )
}
