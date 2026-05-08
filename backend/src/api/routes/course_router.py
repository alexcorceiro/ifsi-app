from fastapi import APIRouter

from api.controller.course_controller import (
    create_course, get_course_detail, list_courses, update_course,
      upload_course_cover, list_course_sections, create_course_section,
      delete_course, list_course_tags, list_source_media, list_source_pages, reprocess_source_content, list_draft_courses, create_draft_course, get_draft_course_detail, publish_draft_course
)

router = APIRouter(prefix="/course", tags=["course"])




router.post("/draft")(create_draft_course)
router.get("/drafts")(list_draft_courses)
router.get("/draft/{course_id}")(get_draft_course_detail)
router.post("/draft/{course_id}/publish")(publish_draft_course)

router.post("/create")(create_course)
router.post("/{course_id}/cover")(upload_course_cover)
router.post("/{course_id}/sections")(create_course_section)
router.get("/tags")(list_course_tags)
router.get("/")(list_courses)
router.get("/{course_id}")(get_course_detail)
router.get("/{course_id}/sections")(list_course_sections)
router.get("/sources/{source_id}/pages")(list_source_pages)
router.get("/sources/{source_id}/media")(list_source_media)
router.post("/sources/{source_id}/reprocess")(reprocess_source_content)
router.patch("/{course_id}")(update_course)
router.delete("/{course_id}")(delete_course)