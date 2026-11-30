"""Public patient report page (/r/{token}) and JSON API (/api/r/{token})."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.db import db_session
from app.services.report import translate_report_data

router = APIRouter(tags=["report"])
REPORT_HTML = Path(__file__).resolve().parents[1] / "static" / "report.html"


@router.get("/r/{token}", include_in_schema=False)
def serve_public_report(token: str) -> FileResponse:
    """Serve the public patient report page (token is the access control)."""
    with db_session() as conn:
        row = conn.execute(
            "SELECT id FROM visits WHERE report_token = ? AND approved_at IS NOT NULL",
            (token,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found or not yet approved")
    return FileResponse(REPORT_HTML)


@router.get("/api/r/{token}")
async def get_public_report_data(token: str, lang: str | None = None) -> dict[str, Any]:
    """Return approved structured report data for /r/{token}, optionally translated."""
    with db_session() as conn:
        row = conn.execute(
            "SELECT v.id, v.started_at, v.approved_at, v.structured_json, v.report_language, "
            "p.name AS patient_name, c.doctor_name, c.name AS clinic_name "
            "FROM visits v "
            "JOIN patients p ON v.patient_id = p.id "
            "LEFT JOIN clinics c ON c.id = 1 "
            "WHERE v.report_token = ? AND v.approved_at IS NOT NULL",
            (token,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Report not found or not yet approved")

    raw_report = json.loads(str(row["structured_json"] or "{}"))
    target_lang = lang or str(row["report_language"] or "en-IN")
    translated = await translate_report_data(raw_report, target_lang)

    return {
        "visit_id": int(row["id"]),
        "patient_name": str(row["patient_name"]),
        "doctor_name": str(row["doctor_name"] or "Dr. Demo"),
        "clinic_name": str(row["clinic_name"] or "Vaani Demo Clinic"),
        "visit_date": str(row["started_at"])[:10],
        "approved_at": str(row["approved_at"]),
        "language": target_lang,
        "provenance": f"Generated from the recorded visit, approved by {row['doctor_name'] or 'Dr. Demo'} on {str(row['approved_at'])[:10]}",
        "report": translated,
    }
