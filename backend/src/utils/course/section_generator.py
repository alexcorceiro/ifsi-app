from __future__ import annotations
from typing import Any, Dict, List, Optional
from .pdf_analysis import estimate_reading_minutes
from schema.Courses_section_schema import SectionCandidate
from schema.courses import ExtractionPage, DetectedHeading
import re


def clean_title(value: Optional[str], fallback: str) -> str:
    if not value : 
        return fallback
    
    lines = [line.strip() for line in value.splitlines() if line.strip()]

    if not lines: 
        return fallback
    
    title = lines[0]

    if len(title) > 90:
        title = title[:87].rstrip() + "..."
    return title or fallback

def generate_sections_from_pages(
    *,
    pages: List[Dict[str, Any]],
    doc_mode: str,
) -> List[Dict[str, Any]]:
    """
    V1 simple et robuste :
    - 1 page PDF = 1 section
    - utile pour tester la chaîne complète
    - scalable ensuite vers regroupement par headings
    """

    sections: List[Dict[str, Any]] = []

    for index, page in enumerate(pages, start=1):
        page_no = int(page.get("page_no") or index)
        text = page.get("text") or page.get("ocr_text") or None
        layout_type = page.get("layout_type") or "unknown"

        if doc_mode == "SLIDE":
            generation_mode = "AUTO_SLIDE"
            section_type = "SLIDE"
        else:
            generation_mode = "AUTO_CHAPTER"
            section_type = "CONTENT"

        if layout_type == "title_only":
            title = clean_title(text, f"Titre page {page_no}")
        else:
            title = clean_title(text, f"Page {page_no}")

        sections.append(
            {
                "parent_id": None,
                "position": page_no,
                "title": title,
                "content_md": text,
                "section_type": section_type,
                "pedagogical_objectives": None,
                "estimated_minutes": estimate_reading_minutes(text),
                "difficulty": None,
                "source_page_start": page_no,
                "source_page_end": page_no,
                "generation_mode": generation_mode,
            }
        )

    return sections


def generate_sections_from_pages(
        pages: List[ExtractionPage],
        headings: List[DetectedHeading],
        *,
        mode: str = "AUTO_CHAPTER",
) -> List[SectionCandidate]:
    
    if mode == "AUTO_SLIDE":
        return _generate_slide_sections(pages)
    return _generate_chapter_sections(pages, headings)


def _generate_slide_sections(pages: List[ExtractionPage]) -> List[SectionCandidate]:
    candidates: List[SectionCandidate] = []
    position = 1
    skip_next = False
 
    for i, page in enumerate(pages):
        if skip_next:
            skip_next = False
            continue
 
        text = page.text or ""
        lines = [l.strip() for l in text.splitlines() if l.strip()]
 
        # Page titre suivie d'une page contenu → fusion
        if (page.layout_type == "title_only"
                and i + 1 < len(pages)
                and pages[i + 1].layout_type in ("title_content", "content_only")):
            title = lines[0][:255] if lines else f"Section {position}"
            next_page = pages[i + 1]
            content = next_page.text or ""
            next_lines = [l.strip() for l in content.splitlines() if l.strip()]
            
            if next_lines and next_lines[0].lower() == title.lower():
                next_lines = next_lines[1:]
            candidates.append(SectionCandidate(
                position=position,
                title=title,
                content_md="\n\n".join(next_lines) if next_lines else None,
                section_type=_infer_section_type(title, position, len(pages)),
                generation_mode="AUTO_SLIDE",
                source_page_start=page.page_no,
                source_page_end=next_page.page_no,
                page_nos=[page.page_no, next_page.page_no],
            ))
            skip_next = True
            position += 1
            continue
 
        
        title = lines[0][:255] if lines else f"Page {page.page_no}"
        body_lines = lines[1:] if len(lines) > 1 else []
 
        candidates.append(SectionCandidate(
            position=position,
            title=title,
            content_md="\n\n".join(body_lines) if body_lines else None,
            section_type=_infer_section_type(title, position, len(pages)),
            generation_mode="AUTO_SLIDE",
            source_page_start=page.page_no,
            source_page_end=page.page_no,
            page_nos=[page.page_no],
        ))
        position += 1
 
    return candidates


def _generate_chapter_sections(
        pages: List[ExtractionPage],
        headings: List[DetectedHeading]
) -> List[SectionCandidate]:
    
    if not headings:
        return _generate_slide_sections(pages)
    
    heading_index: Dict[int, DetectedHeading] = {
        h.page_no: h for h in headings if h.heading_level == 1
    }

    candidates: List[SectionCandidate] = []
    position = 1

    current_title: Optional[str] = None
    current_start: Optional[str] = None
    current_pages: List[ExtractionPage] = []

    def flush_section() -> None:
        nonlocal position, current_title, current_start, current_pages
        if not current_pages:
            return
        
        content_parts: List[str] = []
        for p in current_pages:
            if p.text and p.layout_type not in ("title_only",):
                lines = [l.strip() for l in p.text.splitlines() if l.strip()]
                if lines:
                    content_parts.append("\n".join(lines))
 
        title = current_title or f"Section {position}"
        candidates.append(SectionCandidate(
            position=position,
            title=title[:255],
            content_md="\n\n---\n\n".join(content_parts) if content_parts else None,
            section_type=_infer_section_type(title, position, len(pages)),
            generation_mode="AUTO_CHAPTER",
            source_page_start=current_pages[0].page_no,
            source_page_end=current_pages[-1].page_no,
            page_nos=[p.page_no for p in current_pages],
        ))
        position += 1
        current_title = None
        current_start = None
        current_pages = []
 
    for page in pages:
        if page.page_no in heading_index:
            flush_section()
            current_title = heading_index[page.page_no].heading_text
            current_start = page.page_no
            # La page titre elle-même n'est pas ajoutée au contenu
            if page.layout_type != "title_only":
                current_pages.append(page)
        else:
            current_pages.append(page)
 
    flush_section()
    return candidates

def _infer_section_type(title: str, position: int, total_pages: int) -> str:
    """Déduit le type de section depuis le titre et sa position."""
    title_lower = title.lower()
    if position == 1 or re.search(r"\bintroduction\b", title_lower):
        return "INTRO"
    if re.search(r"\b(résumé|conclusion|synthèse|bilan)\b", title_lower):
        return "SUMMARY"
    if re.search(r"\b(quizz?|qcm|exercice|correction)\b", title_lower):
        return "QUIZ"
    return "CHAPTER"