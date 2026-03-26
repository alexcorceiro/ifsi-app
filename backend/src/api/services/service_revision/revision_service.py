from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from core.revision_repo import RevisionRepo
from core.revision_srs_repo import RevisionSrsRepo
from core.gamification_repo import GamificationRepo
from core.revision_fav_repo import RevisionFavRepo
from datetime import datetime, timezone

def _now_utc():
    return datetime.now(timezone.utc)
def _fetchone_dict(cur) -> Optional[Dict[str, Any]]:
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return dict(zip(cols, row))


def _fetchall_dict(cur) -> List[Dict[str, Any]]:
    rows = cur.fetchall()
    if not rows:
        return []
    if isinstance(rows[0], dict):
        return rows
    cols = [d.name if hasattr(d, "name") else d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in rows]

def _make_card_from_item(item: Dict[str, Any]) -> Dict[str, str] | None:
    t = item["item_type"]
    title = (item.get("title") or "").strip()
    body = (item.get("body_md") or "").strip()

    if t in ("SECTION", "HEADING"):
        return None

    if t == "DEFINITION":
        front = f"Definis : {title}" if title else "Definis :"
        back = body
    elif t == "FORMULA":
        front = f"Rappelle la formule/repere : {title}" if title else "Rappelle la formule/repere :"
        back = body
    elif t == "WARNING":
        front = title if title else "Quels sont les points de vigilance ?"
        back = body
    elif t == "STEP":
        front = title if title else "Quelles sont les etapes ?"
        back = body
    else:
        # BULLET, EXAMPLE, QA, etc.
        front = title if title else f"Explique ({t})"
        back = body

    if not back:
        return None

    return {"front_md": front, "back_md": back}

     
class RevisionService:
    def __init__(self, conn) :
        self.conn = conn


    
    def render_sheet_blocks(self, sheet_id: int) -> Dict[str, Any]:
       
        with self.conn.cursor() as cur:
            # Sheet
            cur.execute(
                """
                SELECT
                  id, course_id, version_id, target_type, target_id,
                  title, status, content_md, created_at, updated_at
                FROM revision.revision_sheets
                WHERE id=%s
                """,
                (sheet_id,),
            )
            sheet = _fetchone_dict(cur)
            if sheet is None:
                raise ValueError("sheet not found")

            # Items
            cur.execute(
                """
                SELECT
                  id, sheet_id, item_type, position, title, body_md,
                  source_id, page_start, page_end, created_at
                FROM revision.revision_sheet_items
                WHERE sheet_id=%s
                ORDER BY position ASC, id ASC
                """,
                (sheet_id,),
            )
            items = _fetchall_dict(cur)

            # Assets
            cur.execute(
                """
                SELECT
                  id, sheet_id, asset_type, source_id, file_url,
                  anchor, anchor_item_id,
                  page_no, x, y, w, h, z_index,
                  caption_md, meta, created_at
                FROM revision.sheet_assets
                WHERE sheet_id=%s
                ORDER BY page_no ASC, z_index ASC, id ASC
                """,
                (sheet_id,),
            )
            assets = _fetchall_dict(cur)

        # Groupement items
        blocks: Dict[str, List[Dict[str, Any]]] = {}
        for it in items:
            t = it.get("item_type") or "BULLET"
            blocks.setdefault(t, []).append(it)

        # Groupement assets
        assets_by_page: Dict[str, List[Dict[str, Any]]] = {}
        for a in assets:
            p = str(a.get("page_no") or 1)
            assets_by_page.setdefault(p, []).append(a)

        return {
            "sheet_id": sheet["id"],
            "sheet": sheet,
            "items": items,
            "assets": assets,
            "blocks": blocks,
            "assets_by_page": assets_by_page,
        }

    @staticmethod
    def _validate_sheet_target(payload: dict) -> None:
        has_target = payload.get("target_type") is not None and payload.get("target_id") is not None
        has_course = payload.get("course_id") is not None
        if not (has_target or has_course):
            raise ValueError("sheet must have target_type+target_id or course_id")
    
    @staticmethod
    def _validate_asset_anchor(payload: Dict[str, Any]) -> None:
        if payload.get("anchor") == "ITEM" and not payload.get("anchor_item_id"):
            raise ValueError("anchor_item_id required when anchor=ITEM")
        if not payload.get("source_id") and not payload.get("file_url"):
            raise ValueError("asset must provide source_id or file_url")
        
    def create_sheet(self, payload: Dict[str, Any]) -> int:
        self._validate_sheet_target(payload)
        with self.conn.cursor() as cur:
            return RevisionRepo.create_sheet(cur, payload)
        
    def list_sheets(
        self,
        *,
        course_id: Optional[int],
        version_id: Optional[int],
        target_type: Optional[str],
        target_id: Optional[int],
        status: Optional[str],
        limit: int,
        offset: int,
    ) -> List[Dict[str, Any]]:
        with self.conn.cursor() as cur:
            return RevisionRepo.list_sheets(
                cur,
                course_id=course_id,
                version_id=version_id,
                target_type=target_type,
                target_id=target_id,
                status=status,
                limit=limit,
                offset=offset,
            )   

    def get_sheet(self, sheet_id: int):
     with self.conn.cursor() as cur:
        sheet = RevisionRepo.get_sheet(cur, sheet_id)
        if not sheet:
            raise ValueError("sheet not found")
        return sheet

    def get_sheet_full(self, sheet_id: int) -> Dict[str, Any]:

         with self.conn.cursor() as cur:
            sheet = RevisionRepo.get_sheet(cur, sheet_id)   # objet dict
            items = RevisionRepo.list_items(cur, sheet_id)  # list
            assets = RevisionRepo.list_assets(cur, sheet_id) # list

            return {"sheet": sheet, "items": items, "assets": assets}
         
    
    def update_sheet(self , sheet_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
       touches_target = any(k in payload for k in ("target_type", "target_id", "course_id"))
       if touches_target:
            existing = self.get_sheet(sheet_id)
            merged = {**existing, **{k: v for k, v in payload.items() if v is not None}}
            self._validate_sheet_target(merged)

       with self.conn.cursor() as cur:
            updated = RevisionRepo.update_sheet(cur, sheet_id, payload)
            if updated is None:
                return self.get_sheet(sheet_id)
            return updated
        
    def delete_sheet(self, sheet_id: int) -> bool:
        with self.conn.cursor() as cur:
            ok = RevisionRepo.delete_sheet(cur, sheet_id)
            if not ok:
                raise ValueError("sheet not found")
            return True
        
    def publish_sheet(self, user_id: int, sheet_id: int, due_now: bool = True) -> dict:
        with self.conn.cursor() as cur:
            sheet = RevisionRepo.get_sheet(cur, sheet_id)
            if sheet is None:
                raise ValueError("sheet introuvable")

            items = RevisionRepo.list_items(cur, sheet_id)

            # 1) upsert flashcards
            flashcard_ids = RevisionSrsRepo.upsert_flashcards_from_sheet_items(cur, sheet_id, items)
            flashcards_total = len(flashcard_ids)

            # 2) init SRS
            created = RevisionSrsRepo.bulk_init_schedules(cur, user_id, flashcard_ids, due_now=due_now)
            skipped = flashcards_total - int(created)

            # 3) mettre la sheet en PUBLISHED (optionnel mais logique)
            RevisionRepo.update_sheet(cur, sheet_id, {"status": "PUBLISHED"})

            return {
                "sheet_id": sheet_id,
                "flashcards_total": flashcards_total,
                "srs_total": flashcards_total,
                "srs_created": int(created),
                "srs_skipped": int(skipped),
                "ready_due": flashcards_total if due_now else 0,
            }
    
    def add_item(self, payload: Dict[str, Any]) -> int:
        sheet_id = payload["sheet_id"]
        # vérifie sheet existe
        _ = self.get_sheet(sheet_id)
        with self.conn.cursor() as cur:
            return RevisionRepo.create_item(cur, payload)

    def list_items(self, sheet_id: int) -> List[Dict[str, Any]]:
        _ = self.get_sheet(sheet_id)
        with self.conn.cursor() as cur:
            return RevisionRepo.list_items(cur, sheet_id)

    def delete_item(self, item_id: int) -> bool:
        with self.conn.cursor() as cur:
            ok = RevisionRepo.delete_item(cur, item_id)
            if not ok:
                raise ValueError("item not found")
            return True
        
    def add_asset(self, payload: Dict[str, Any]) -> int:
        sheet_id = payload["sheet_id"]
        _ = self.get_sheet(sheet_id)

        self._validate_asset_anchor(payload)

        # si anchor_item_id donné, on peut vérifier que l'item appartient au sheet
        anchor_item_id = payload.get("anchor_item_id")
        if payload.get("anchor") == "ITEM" and anchor_item_id:
            items = self.list_items(sheet_id)
            if not any(int(i["id"]) == int(anchor_item_id) for i in items):
                raise ValueError("anchor_item_id does not belong to sheet")

        with self.conn.cursor() as cur:
            return RevisionRepo.create_asset(cur, payload)

    def list_assets(self, sheet_id: int) -> List[Dict[str, Any]]:
        _ = self.get_sheet(sheet_id)
        with self.conn.cursor() as cur:
            return RevisionRepo.list_assets(cur, sheet_id)

    def delete_asset(self, asset_id: int) -> bool:
        with self.conn.cursor() as cur:
            ok = RevisionRepo.delete_asset(cur, asset_id)
            if not ok:
                raise ValueError("asset not found")
            return True
        
    def render_sheet_pages(self, sheet_id: int) -> Dict[str, Any]:
        data = self.render_sheet_blocks(sheet_id)

        sheet: Dict[str, Any] = data["sheet"]
        blocks: Dict[str, List[Dict[str, Any]]] = data.get("blocks") or {}
        assets_by_page: Dict[str, List[Dict[str, Any]]] = data.get("assets_by_page") or {}

        # pages présentes selon assets, sinon au moins 1
        page_nos: List[int] = []
        for k in assets_by_page.keys():
            try:
                page_nos.append(int(k))
            except Exception:
                continue

        max_page = max(page_nos) if page_nos else 1

        default_layout: Dict[str, Any] = {
            "format": "A4",
            "unit": "px",
            "width": 794,
            "height": 1123,
            "margin": 24,
        }

        pages: List[Dict[str, Any]] = []
        for p in range(1, max_page + 1):
            pages.append(
                {
                    "page_no": p,
                    "blocks": blocks,
                    "assets": assets_by_page.get(str(p), []),
                    "layout": default_layout,
                }
            )

        return {
            "sheet_id": sheet["id"],
            "title": sheet.get("title"),
            "status": sheet.get("status"),
            "page_count": max_page,
            "pages": pages,
        }
    
    def reorder_items(self, sheet_id: int, moves: list[dict[str, Any]]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            updated = RevisionRepo.reoder_items(cur, sheet_id, moves)
            return {"sheet_id": sheet_id, "updated": updated}
        
    def bulk_update_items(self, sheet_id: int, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            updated = RevisionRepo.bulk_update_items(cur, sheet_id, updates)
            return {"sheet_id": sheet_id, "updated": updated}
        
    def generate_flashcards_from_sheet(self, sheet_id: int, dry_run: bool, tags: List[str]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            items = RevisionRepo.list_sheet_items_for_generate(cur, sheet_id)

            created_items = []
            skipped = 0

            for it in items:
                card = _make_card_from_item(it)
                if not card:
                    skipped += 1
                    continue

                source_item_id = int(it["id"])
                # dédup via source
                if RevisionRepo.flashcard_exists_by_source(cur, "revision_sheet", sheet_id, source_item_id):
                    skipped += 1
                    continue


                payload = {
                    "front_md": card["front_md"],
                    "back_md": card["back_md"],
                    "tags": tags,
                    "source_type": "revision_sheet",
                    "source_id": sheet_id,
                    "source_item_id": source_item_id,
                }

                if dry_run:
                    created_items.append({**payload, "id": None})
                else:
                    fid = RevisionRepo.create_flashcard_generated(cur, payload)
                    created_items.append({**payload, "id": fid})

            return {
                "sheet_id": sheet_id,
                "dry_run": dry_run,
                "created": sum(1 for x in created_items if x["id"] is not None) if not dry_run else len(created_items),
                "skipped": skipped,
                "items": created_items[:50],  # éviter réponse énorme
            }    
    
    def purge_flashcards_for_sheet(self, sheet_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            deleted = RevisionRepo.delete_flashcards_generated_by_sheet(cur, sheet_id)
            return {"sheet_id":sheet_id, "deleted": deleted}

    def list_generated_flashcards(self, sheet_id: int, limit: int = 50, offset: int = 0) -> Dict[str, Any]:
        limit = max(1, min(int(limit), 200))
        offset = max(0, int(offset))

        with self.conn.cursor() as cur:
            items = RevisionRepo.list_generated_flashcards_by_sheet(cur, sheet_id, limit, offset)
            total = RevisionRepo.count_generated_flashcards_by_sheet(cur, sheet_id)
            return {"sheet_id": sheet_id, "items": items, "total": total, "limit": limit, "offset": offset}

    def purge_flashcards_for_sheet(self, sheet_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            deleted = RevisionRepo.delete_flashcards_generated_by_sheet(cur, sheet_id)
            return {"sheet_id": sheet_id, "deleted": deleted}
        
    def publish(self, user_id: int, sheet_id: int, due_now: bool = True, meta: Dict[str, Any] | None = None):
        meta = meta or {}

        with self.conn.cursor() as cur:
            items = RevisionRepo.get_sheet_items(cur, sheet_id)
            if not items:
                raise ValueError("sheet vide ou introuvable")

            items_rows = []
            for r in items:
                item_id = int(r[0])
                item_type = r[1]
                position = int(r[2])
                title = (r[3] or "").strip()
                body_md = (r[4] or "").strip()

                
                front_md = title if title else f"Point #{position}"
                back_md = body_md

                

                items_rows.append((item_id, front_md, back_md))

            flashcard_ids = RevisionRepo.upsert_flashcards_from_sheet(cur, sheet_id, items_rows)

            if due_now:
                now = _now_utc()
                RevisionSrsRepo.bulk_upsert_schedules_due_now(cur, user_id, flashcard_ids, now)

            due_now_count = RevisionSrsRepo.count_due_now(cur, user_id) if due_now else 0

            
            if GamificationRepo.is_enabled(cur):
                GamificationRepo.log_event(
                    cur,
                    user_id,
                    "sheet_published",
                    event_props={
                        "sheet_id": int(sheet_id),
                        "items_total": len(items_rows),
                        "flashcards_upserted": len(flashcard_ids),
                        "due_now": bool(due_now),
                        "due_now_count": int(due_now_count),
                    },
                    context={"meta": meta},
                )

           
            badge_unlocked = False
            if GamificationRepo.is_enabled(cur):
                badge_unlocked = GamificationRepo.maybe_unlock_first_publish(cur, user_id)

            next_url = "/api/revision/flashcards/due?limit=20"

            return {
                "sheet_id": int(sheet_id),
                "flashcards_total": len(items_rows),
                "flashcards_upserted": len(flashcard_ids),
                "due_now": bool(due_now),
                "due_now_count": int(due_now_count),
                "badge_first_publish_unlocked": bool(badge_unlocked),
                "next_url": next_url,
            }

    def update_sheet_tags(self, sheet_id: int, tags: List[str]) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            return RevisionRepo.update_sheet_tags(cur, sheet_id, tags)
    
    
    def favorite_add(self, user_id: int, sheet_id: int) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            RevisionFavRepo.favorite_add(cur, user_id, sheet_id)
            return {"sheet_id": sheet_id, "is_favorite": True}
        
    def favorite_remove(self, user_id: int, sheet_id: int) -> dict:
        with self.conn.cursor() as cur:
            if not RevisionRepo.sheet_exists(cur, sheet_id):
                raise ValueError("sheet not found")

            deleted = RevisionFavRepo.favorite_remove(cur, user_id, sheet_id)

        # deleted vaut 0 si pas favori, 1 si supprimé
        return {"sheet_id": sheet_id, "is_favorite": False}

    def favorites_list(self, user_id: int, limit: int, offset: int, sort: str, order: str) -> Dict[str, Any]:
        with self.conn.cursor() as cur:
            total, items = RevisionFavRepo.favorites_list(
                cur, user_id=user_id, limit=limit, offset=offset, sort=sort, order=order
            )
        return {"limit": limit, "offset": offset, "total": total, "items": items}
        