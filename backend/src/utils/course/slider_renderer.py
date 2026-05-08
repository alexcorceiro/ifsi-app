"""
utils/slide_renderer.py
 
Utilitaire de rendu pour les PDFs de type "slides" (format paysage, peu de texte).
Responsabilités :
  - Nettoyer et structurer le texte brut extrait d'une slide
  - Construire un Markdown lisible depuis les lignes d'une slide
  - Détecter les éléments visuels spéciaux (puces, numérotation, tableaux inline)
  - Générer un titre propre depuis la première ligne significative
  - Produire un résumé court (description_short) pour la liste de cours
 
Aucune dépendance DB ni Pydantic : fonctions pures testables.
"""
from __future__ import annotations
from typing import List, Optional, Tuple
from patterns_pdf import _SEPARATOR_RE, _PAGE_NUMBER_RE, _CORRECTION_RE, _QUIZ_TITLE_RE

def clean_slide_text(raw_text: str) -> List[str]:
     if not raw_text:
        return []
 
     lines: List[str] = []
     for raw_line in raw_text.splitlines():
        line = raw_line.strip()
 
        # Supprimer lignes vides, séparateurs, numéros de page seuls
        if not line:
            continue
        if _SEPARATOR_RE.match(line):
            continue
        if _PAGE_NUMBER_RE.match(line):
            continue
 
        lines.append(line)
 
     return lines

def extract_slide_title(lines: List[str]) -> Tuple[str, List[str]]:
    """
    Extrait le titre d'une slide depuis ses lignes nettoyées.
    Retourne (titre, lignes_restantes).
 
    Règle : le titre est la première ligne non vide, tronquée à 255 chars.
    Les lignes restantes constituent le corps.
    """
    if not lines:
        return ("Slide sans titre", [])
 
    title = lines[0][:255]
 
    # Si la première ligne est très longue → probablement pas un titre
    # On tronque proprement sur le dernier mot
    if len(lines[0]) > 120:
        words = lines[0].split()
        title = " ".join(words[:12]) + "…"
 
    return (title, lines[1:])
 
def classify_slide_kind(
    title: str,
    body_lines: List[str],
    image_count: int = 0,
) -> str:
   
    if not body_lines and image_count == 0:
        return "title"
 
    if _CORRECTION_RE.match(title):
        return "correction"
 
    if _QUIZ_TITLE_RE.match(title):
        return "quiz"
 
    if image_count >= 2 and len(body_lines) < 5:
        return "image"
 
    if image_count >= 1 and len(body_lines) >= 5:
        return "mixed"
 
    if len(body_lines) >= 3:
        return "content"
 
    return "title"