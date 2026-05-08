from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
import fitz
import hashlib
import io
import re
from schema.courses import ( PdfAnalysisResult, ExtractionPage, DocumentMetadata, DetectedHeading, ExtractionMedia)
from patterns_pdf import _HEADING_PATTERNS, _AUTHOR_PATTERNS, _INSTITUTION_PATTERNS, _YEAR_PATTERN, _QUIZ_KEYWORDS, _TABLE_MARKERS

def detect_layout_type(*, text: str, word_count: int, images_count: int, aspect_ratio: float) -> str:
        if word_count <= 12 and images_count == 0:
            return "title_only"

        if images_count >= 3:
            return "image_heavy"

        if word_count >= 200:
            return "content_only"

        if text and word_count < 80:
            return "title_content"

        return "unknown"

def extract_pdf_page_analytsis(pdf_bytes: bytes) -> List[Dict[str, Any]]:
        if not pdf_bytes:
            raise ValueError("Le PDF est vide.")

        if not pdf_bytes.lstrip().startswith(b"%PDF"):
            raise ValueError("Le fichier fourni n'est pas un PDF valide.")

        pages: List[Dict[str, Any]] = []

        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Impossible d'ouvrir le PDF: {str(exc)}")

        try:
            if doc.page_count <= 0:
                raise ValueError("Le PDF ne contient aucune page exploitable.")

            for index, page in enumerate(doc, start=1):
                try:
                    text = (page.get_text("text") or "").strip()
                except Exception:
                    text = ""

                words = text.split() if text else []
                word_count = len(words)

                try:
                    images_count = len(page.get_images(full=True))
                except Exception:
                    images_count = 0

                rect = page.rect
                aspect_ratio = round(rect.width / rect.height, 3) if rect.height else 0

                layout_type = detect_layout_type(
                    text=text,
                    word_count=word_count,
                    images_count=images_count,
                    aspect_ratio=aspect_ratio,
                )

                is_title_page = layout_type == "title_only"

                pages.append(
                    {
                        "page_no": index,
                        "text": text or None,
                        "ocr_text": None,
                        "word_count": word_count,
                        "is_title_page": is_title_page,
                        "layout_type": layout_type,
                        "aspect_ratio": aspect_ratio,
                    }
                )
        finally:
            doc.close()

        return pages

def estimate_reading_minutes(text: Optional[str]) -> int:
    if not text:
        return 5

    word_count = len(text.split())

    if word_count <= 0:
        return 5

    return max(5, min(45, round(word_count / 140))) 

def analyze_pdf(
    pdf_bytes: bytes,
    *,
    extract_media: bool = True,
    min_words_for_content: int = 30,
    max_words_for_title: int = 20,
    slide_aspect_ratio_threshold: float = 1.3,
    min_media_size_px: int = 50,
) -> PdfAnalysisResult:
    
    if not pdf_bytes:
        raise ValueError("pdf_bytes vide. ")
    if not pdf_bytes.lstrip().startswith(b"%PDF"):
        raise ValueError("Signature PDF invalide . ")
    
    checksum = hashlib.md5(pdf_bytes).hexdigest()

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc :
        raise ValueError(f"Impossible d'ouvrir le PDF : {exc}")  from exc
    
    try:
        result = PdfAnalysisResult(
            page_count=doc.page_count,
            checksum_md5=checksum,
        )

        slide_count = 0
        for page_idx, page in enumerate(doc, start=1):
            extracted = _extract_page(
                page=page,
                page_no=page_idx,
                min_words_for_content=min_words_for_content,
                max_words_for_title=max_words_for_title,
                slide_aspect_ratio_threshold=slide_aspect_ratio_threshold
            ) 
            result.pages.append(extracted)
            if extracted.aspect_ratio >= slide_aspect_ratio_threshold:
                slide_count += 1
            
            if extract_media:
                for media_item in _extract_page_media(
                    page=page,
                    page_no=page_idx,
                    min_size_px=min_media_size_px
                ):
                    result.media.append(media_item)
        
        if doc.page_count > 0 :
            result.slide_ratio = round(slide_count / doc.page_count, 3)
            result.is_slide_document = result.slide_ratio >= 0.55

        result.headings = _detect_headings(result.pages)

        first_pages_text = "\n".join(
            p.text or "" for p in result.pages[:2]
        )

        result.metadata = _extract_document_metadata(first_pages_text)
    
    finally:
    
        doc.close()
    return result


def _extract_page(
        page: fitz.Page,
        page_no: int, 
        min_words_for_content: int, 
        max_words_for_title: int, 
        slide_aspect_ratio_threshold: float,
) -> ExtractionPage: 
    
    text = (page.get_text("text") or "").strip()
    words = text.split() if text else []
    word_count = len(words)

    page_rect = page.rect
    aspect_ratio = round(
        page_rect.width / page_rect.height, 3
    ) if page_rect.height > 0 else 1.0 

    image_count = len(page.get_images(full=False))

    layout_type = _classify_layout(
        text=text,
        words=words,
        image_count= image_count,
        aspect_ratio= aspect_ratio,
        min_words_for_content=min_words_for_content,
        max_words_for_title=max_words_for_title,
        slide_aspect_ratio_threshold=slide_aspect_ratio_threshold
    )

    is_title_page = layout_type == "title_only"

    return ExtractionPage(
        page_no=page_no,
        text=text or None,
        ocr_text=None,
        word_count=word_count,
        is_title_page=is_title_page,
        layout_type=layout_type,
        aspect_ratio=aspect_ratio,
        image_count=image_count,
    )

def _classify_layout(
     text: str,
    words: List[str],
    image_count: int,
    aspect_ratio: float,
    min_words_for_content: int,
    max_words_for_title: int,
    slide_aspect_ratio_threshold: float,
) -> str:
    
    if not text and image_count == 0:
        return "unknown"
    
    if re.search(r"\bCorrection\s+\d+\b", text, re.IGNORECASE):
        return "correction"
    
    if _QUIZ_KEYWORDS.search(text) and len(words) < 120 :
        return "quiz"
    
    if _TABLE_MARKERS.search(text):
        return "table"

    if image_count >= 3 and len(words) < 50 :
        return "image_heavy"

    is_slide = aspect_ratio >= slide_aspect_ratio_threshold
    if len(words) <= max_words_for_title and image_count ==0:
        if is_slide or len(words) <= 8:
            return "title_only"

    if is_slide and len(words) < min_words_for_content:
        return "title_content"

    if len(words)  >= min_words_for_content:
        if is_slide:
            return "title_content"
        return "content_only"
    
    return "unknown"

def _extract_page_media(
    page: fitz.Page,
    page_no: int,
    min_size_px: int = 50,
) -> List[ExtractionPage]:
    items: List[ExtractionPage] = []
 
    try:
        image_list = page.get_images(full=True)
    except Exception:
        return items
 
    for img_index, img_info in enumerate(image_list):
        xref = img_info[0]
        try:
            base_image = page.parent.extract_image(xref)
        except Exception:
            continue
 
        if not base_image:
            continue
 
        img_bytes = base_image.get("image")
        if not img_bytes:
            continue
 
        w = base_image.get("width", 0)
        h = base_image.get("height", 0)
 
        if w < min_size_px or h < min_size_px:
            continue
 
        ext = base_image.get("ext", "png").lower()
        mime_map = {"png": "image/png", "jpg": "image/jpeg",
                    "jpeg": "image/jpeg", "gif": "image/gif",
                    "bmp": "image/bmp", "tiff": "image/tiff"}
        mime_type = mime_map.get(ext, f"image/{ext}")
 
        checksum = hashlib.md5(img_bytes).hexdigest()
 
        bbox = None
        try:
            img_rects = page.get_image_rects(xref)
            if img_rects:
                r = img_rects[0]
                bbox = {"x0": r.x0, "y0": r.y0, "x1": r.x1, "y1": r.y1}
        except Exception:
            pass
 
        items.append(ExtractionPage(
            page_no=page_no,
            index=img_index,
            kind="figure",
            mime_type=mime_type,
            data=img_bytes,
            checksum_md5=checksum,
            width_px=w if w > 0 else None,
            height_px=h if h > 0 else None,
            bbox=bbox,
            caption=None,
        ))
 
    return items
 
 
def _detect_headings(pages: List[ExtractionPage]) -> List[DetectedHeading]:
    """
    Détecte les titres de chapitres à partir des pages extraites.
 
    Stratégie :
    1. Pages title_only → titre de niveau 1 (confiance haute)
    2. Première ligne des pages title_content → potentiel titre
    3. Lignes courtes en majuscules dans content_only → titre niveau 2
    """
    headings: List[DetectedHeading] = []
 
    for page in pages:
        text = page.text or ""
        lines = [l.strip() for l in text.splitlines() if l.strip()]
 
        if not lines:
            continue
 
        if page.layout_type == "title_only":
            main_line = lines[0]
            level, confidence = _score_heading(main_line)
            headings.append(DetectedHeading(
                page_no=page.page_no,
                heading_text=main_line[:255],
                heading_level=level,
                confidence=min(confidence + 0.15, 1.0),  # Bonus page titre
            ))
            continue
 
        if page.layout_type == "title_content":
            first_line = lines[0]
            if len(first_line) <= 120:
                level, confidence = _score_heading(first_line)
                if confidence >= 0.5:
                    headings.append(DetectedHeading(
                        page_no=page.page_no,
                        heading_text=first_line[:255],
                        heading_level=level,
                        confidence=confidence,
                    ))
 
    seen: set = set()
    unique: List[DetectedHeading] = []
    for h in headings:
        key = h.heading_text.lower().strip()
        if key not in seen:
            seen.add(key)
            unique.append(h)
 
    return unique
 
 
def _score_heading(line: str) -> Tuple[int, float]:
    
    line = line.strip()
    if not line or len(line) > 200:
        return (1, 0.0)
 
    for pattern, level, confidence in _HEADING_PATTERNS:
        if pattern.match(line):
            return (level, confidence)
 
    word_count = len(line.split())
    if word_count <= 4:
        return (2, 0.55)
    if word_count <= 7:
        return (2, 0.45)
 
    return (2, 0.30)
 
 
def _extract_document_metadata(text: str) -> DocumentMetadata:
    """Extrait auteur, institution et année depuis le texte des premières pages."""
    author = None
    institution = None
    academic_year = None
 
   
    for pattern in _AUTHOR_PATTERNS:
        m = pattern.search(text)
        if m:
            author = m.group(1).strip()[:255]
            break
 
    
    for pattern in _INSTITUTION_PATTERNS:
        m = pattern.search(text)
        if m:
            institution = m.group(1).strip()[:255]
            break
 
    
    m = _YEAR_PATTERN.search(text)
    if m:
        y1, y2 = int(m.group(1)), int(m.group(2))
        if y2 == y1 + 1 and 2000 <= y1 <= 2035:
            academic_year = f"{y1}/{y2}"
 
    return DocumentMetadata(
        author=author,
        institution=institution,
        academic_year=academic_year,
    )