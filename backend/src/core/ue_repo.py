from typing import Optional, Any, Dict, List


class UERepo:
    @staticmethod
    def get_program_by_id(cur, program_id: int):
        cur.execute(
            """
            SELECT id, code, label
            FROM academics.programs
            WHERE id = %s
            LIMIT 1
            """,
            (program_id,),
        )

        row = cur.fetchone()

        if not row:
            return None

        return {
            "id": row[0],
            "code": row[1],
            "label": row[2],
        }

    @staticmethod
    def get_ue_by_id(cur, ue_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                id,
                program_id,
                code,
                title,
                description,
                year_no,
                semester_no,
                ects,
                order_no,
                is_active,
                created_at,
                updated_at
            FROM academics.ue
            WHERE id = %s
            LIMIT 1
            """,
            (ue_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "program_id": row[1],
            "code": row[2],
            "title": row[3],
            "description": row[4],
            "year_no": row[5],
            "semester_no": row[6],
            "ects": float(row[7]) if row[7] is not None else None,
            "order_no": row[8],
            "is_active": row[9],
            "created_at": row[10].isoformat() if row[10] else None,
            "updated_at": row[11].isoformat() if row[11] else None,
        }

    @staticmethod
    def get_ue_by_program_and_code(
        cur,
        *,
        program_id: int,
        code: str,
    ) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT id, program_id, code, title
            FROM academics.ue
            WHERE program_id = %s
              AND code = %s
            LIMIT 1
            """,
            (program_id, code),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "program_id": row[1],
            "code": row[2],
            "title": row[3],
        }

    @staticmethod
    def create_ue(cur, *, payload):
        cur.execute(
            """
            INSERT INTO academics.ue (
                program_id,
                code,
                title,
                description,
                year_no,
                semester_no,
                ects,
                order_no,
                is_active
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING
                id,
                program_id,
                code,
                title,
                description,
                year_no,
                semester_no,
                ects,
                order_no,
                is_active,
                created_at,
                updated_at
            """,
            (
                payload.program_id,
                payload.code,
                payload.title,
                payload.description,
                payload.year_no,
                payload.semester_no,
                payload.ects,
                payload.order_no,
                payload.is_active,
            ),
        )

        row = cur.fetchone()

        return {
            "id": row[0],
            "program_id": row[1],
            "code": row[2],
            "title": row[3],
            "description": row[4],
            "year_no": row[5],
            "semester_no": row[6],
            "ects": float(row[7]) if row[7] is not None else None,
            "order_no": row[8],
            "is_active": row[9],
            "created_at": row[10].isoformat() if row[10] else None,
            "updated_at": row[11].isoformat() if row[11] else None,
        }

    @staticmethod
    def list_ues(
        cur,
        *,
        page: int = 1,
        page_size: int = 20,
        q: Optional[str] = None,
        program_id: Optional[int] = None,
        year_no: Optional[int] = None,
        semester_no: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Dict[str, Any]:
        where_clauses = ["1=1"]
        params: List[Any] = []

        if q:
            like_q = f"%{q}%"
            where_clauses.append(
                """
                (
                    ue.code ILIKE %s
                    OR ue.title ILIKE %s
                    OR COALESCE(ue.description, '') ILIKE %s
                )
                """
            )
            params.extend([like_q, like_q, like_q])

        if program_id is not None:
            where_clauses.append("ue.program_id = %s")
            params.append(program_id)

        if year_no is not None:
            where_clauses.append("ue.year_no = %s")
            params.append(year_no)

        if semester_no is not None:
            where_clauses.append("ue.semester_no = %s")
            params.append(semester_no)

        if is_active is not None:
            where_clauses.append("ue.is_active = %s")
            params.append(is_active)

        where_sql = "WHERE " + " AND ".join(where_clauses)

        cur.execute(
            f"""
            SELECT COUNT(*)
            FROM academics.ue ue
            {where_sql}
            """,
            params,
        )
        total = cur.fetchone()[0]

        offset = (page - 1) * page_size

        cur.execute(
            f"""
            SELECT
                ue.id,
                ue.program_id,
                ue.code,
                ue.title,
                ue.description,
                ue.year_no,
                ue.semester_no,
                ue.ects,
                ue.order_no,
                ue.is_active,
                ue.created_at,
                ue.updated_at
            FROM academics.ue ue
            {where_sql}
            ORDER BY
                ue.program_id ASC,
                ue.year_no ASC,
                ue.semester_no ASC,
                ue.order_no ASC,
                ue.id ASC
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )
        rows = cur.fetchall()

        items = []
        for row in rows:
            items.append({
                "id": row[0],
                "program_id": row[1],
                "code": row[2],
                "title": row[3],
                "description": row[4],
                "year_no": row[5],
                "semester_no": row[6],
                "ects": float(row[7]) if row[7] is not None else None,
                "order_no": row[8],
                "is_active": row[9],
                "created_at": row[10].isoformat() if row[10] else None,
                "updated_at": row[11].isoformat() if row[11] else None,
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    @staticmethod
    def get_ue_detail(cur, ue_id: int) -> Optional[Dict[str, Any]]:
        cur.execute(
            """
            SELECT
                ue.id,
                ue.program_id,
                ue.code,
                ue.title,
                ue.description,
                ue.year_no,
                ue.semester_no,
                ue.ects,
                ue.order_no,
                ue.is_active,
                ue.created_at,
                ue.updated_at,
                COUNT(c.id) AS courses_count
            FROM academics.ue ue
            LEFT JOIN academics.courses c ON c.ue_id = ue.id
            WHERE ue.id = %s
            GROUP BY ue.id
            LIMIT 1
            """,
            (ue_id,),
        )
        row = cur.fetchone()
        if not row:
            return None

        return {
            "id": row[0],
            "program_id": row[1],
            "code": row[2],
            "title": row[3],
            "description": row[4],
            "year_no": row[5],
            "semester_no": row[6],
            "ects": float(row[7]) if row[7] is not None else None,
            "order_no": row[8],
            "is_active": row[9],
            "created_at": row[10].isoformat() if row[10] else None,
            "updated_at": row[11].isoformat() if row[11] else None,
            "courses_count": row[12],
        }

    @staticmethod
    def update_ue(cur, ue_id: int, *, payload) -> Optional[Dict[str, Any]]:
        fields = []
        params: List[Any] = []

        for field_name in [
            "program_id",
            "code",
            "title",
            "description",
            "year_no",
            "semester_no",
            "ects",
            "order_no",
            "is_active",
        ]:
            value = getattr(payload, field_name)
            if value is not None:
                fields.append(f"{field_name} = %s")
                params.append(value)

        if not fields:
            return UERepo.get_ue_detail(cur, ue_id)

        fields.append("updated_at = NOW()")
        params.append(ue_id)

        cur.execute(
            f"""
            UPDATE academics.ue
            SET {", ".join(fields)}
            WHERE id = %s
            """,
            params,
        )

        return UERepo.get_ue_detail(cur, ue_id)

    @staticmethod
    def delete_ue(cur, ue_id: int) -> bool:
        cur.execute(
            """
            DELETE FROM academics.ue
            WHERE id = %s
            """,
            (ue_id,),
        )
        return cur.rowcount > 0