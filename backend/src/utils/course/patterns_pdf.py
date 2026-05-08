import re
from typing import Any, Dict, List, Tuple




_HEADING_PATTERNS: List[Tuple[re.Pattern, int, float]] = [
    # (pattern, niveau, confiance)
    (re.compile(r"^Objectif\s+\d+", re.IGNORECASE), 1, 0.98),
    (re.compile(r"^Chapitre\s+\d+", re.IGNORECASE), 1, 0.97),
    (re.compile(r"^UE\s+\d+[\.\d]*", re.IGNORECASE), 1, 0.97),
    (re.compile(r"^\d+[\.\)]\s+[A-ZÉÈÀÙÂÊÎÔÛÇ][a-z]"), 2, 0.88),
    (re.compile(r"^[A-ZÉÈÀÙÂÊÎÔÛÇ\s\-]{6,60}$"), 1, 0.72),
    (re.compile(r"^(Introduction|Conclusion|Rappel|Définition|Résumé)\b", re.IGNORECASE), 2, 0.82),
    (re.compile(r"^(HYGIÈNE|INFECTIOLOGIE|PHARMACOLOGIE|ANATOMIE|PHYSIOLOGIE)\b", re.IGNORECASE), 1, 0.95),
]
 
_AUTHOR_PATTERNS: List[re.Pattern] = [
    re.compile(r"Dr\.?\s+([A-ZÉÈÀ][a-zéèà]+(?:\s+[A-ZÉÈÀ][A-ZÉÈÀ]+))", re.IGNORECASE),
    re.compile(r"Pr\.?\s+([A-ZÉÈÀ][a-zéèà]+(?:\s+[A-ZÉÈÀ][A-ZÉÈÀ]+))", re.IGNORECASE),
    re.compile(r"(?:Auteur|Rédigé par|Présenté par)\s*:\s*(.+)", re.IGNORECASE),
]
 
_INSTITUTION_PATTERNS: List[re.Pattern] = [
    re.compile(r"(CHU\s+(?:de\s+)?[A-ZÉÈÀ][a-zéèà]+)", re.IGNORECASE),
    re.compile(r"(IFSI\s+(?:de\s+)?[A-ZÉÈÀ][a-zéèà]+)", re.IGNORECASE),
    re.compile(r"(Université\s+(?:de\s+)?[A-ZÉÈÀ][a-zéèà\s]+)", re.IGNORECASE),
    re.compile(r"(Centre\s+Hospitalier\s+[A-ZÉÈÀ][a-zéèà\s]+)", re.IGNORECASE),
]
 
_YEAR_PATTERN = re.compile(r"(\d{4})\s*/\s*(\d{4})")
 
_QUIZ_KEYWORDS = re.compile(
    r"\b(Quizz?|QCM|Question|Correction|Entourer|Réponse|Vrai|Faux)\b",
    re.IGNORECASE
)
_TABLE_MARKERS = re.compile(r"(\|{2,}|\t{3,}|─{4,}|━{4,})")


# Détection de puces (bullet points) — styles IFSI courants
_BULLET_RE = re.compile(
    r"^\s*(?:"
    r"[»•·▸▹◦‣⁃\-\*]"       # caractères bullet
    r"|»\s+"                  # guillemet double comme bullet
    r"|\d+[\.\)]\s"           # numérotation "1. " ou "1) "
    r"|[a-z][\.\)]\s"         # lettre "a. " ou "a) "
    r")\s*(.+)",
    re.UNICODE,
)
 
# Sous-bullets (indentés)
_SUB_BULLET_RE = re.compile(
    r"^\s{2,}(?:[–\-\*]|»)\s+(.+)",
    re.UNICODE,
)
 
# Séparateurs visuels à supprimer
_SEPARATOR_RE = re.compile(r"^[-─━═_=]{3,}$")
 
# Numéros de page seuls
_PAGE_NUMBER_RE = re.compile(r"^\d{1,3}$")
 
# Patterns "objectif" au sens pédagogique (IFSI)
_OBJECTIVE_RE = re.compile(
    r"^Objectif\s+\d+",
    re.IGNORECASE,
)
 
# Patterns corrections
_CORRECTION_RE = re.compile(
    r"^Correction\s+\d+",
    re.IGNORECASE,
)
 
# Patterns quiz / quizz
_QUIZ_TITLE_RE = re.compile(
    r"^(Quizz?\s+\d+|QCM|Question\s+\d+)",
    re.IGNORECASE,
)
 
# Section spéciale : précautions / protocoles
_PROTOCOL_RE = re.compile(
    r"\b(Précaution|Protocole|Mesure|Standard|Complémentaire)\b",
    re.IGNORECASE,
)
 
# Mots-clés IFSI pour tagging automatique
_IFSI_KEYWORDS: List[Tuple[str, str]] = [
    (r"\bBMR\b", "BMR"),
    (r"\bSARM\b", "SARM"),
    (r"\bBHRe\b", "BHRe"),
    (r"\bEBLSE\b", "EBLSE"),
    (r"\bhygiène\b", "hygiene"),
    (r"\binfection\b", "infection"),
    (r"\bpharmacie\b|pharmacologie", "pharmacologie"),
    (r"\bordonnance\b", "ordonnance"),
    (r"\bantibioti", "antibiotique"),
    (r"\bvaccin\b", "vaccination"),
    (r"\bisolement\b", "isolement"),
    (r"\btransmission\b", "transmission"),
    (r"\bpréc?aution", "precautions"),
]