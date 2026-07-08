"""
Export API — generates PDF and iCal files directly (no Celery required).

Routes:
  POST /api/exports/pdf        → generate and return PDF
  POST /api/exports/calendar   → generate and return .ics file
  POST /api/exports/email      → enqueue email delivery
"""
from __future__ import annotations

import io
import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.exports import (
    CalendarExportRequest,
    EmailExportRequest,
    ExportJobResponse,
    PdfExportRequest,
)
from app.tasks.export_tasks import _build_pdf, _build_ical

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/exports", tags=["Exports"])


@router.post("/pdf", summary="Generate trip plan PDF")
async def export_pdf(
    request: PdfExportRequest,
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """Generate a PDF of the trip plan and return it directly as a download."""
    try:
        pdf_bytes = _build_pdf(request.plan_data)
    except Exception as exc:
        logger.error("pdf_generation_failed", error=str(exc), user_id=str(current_user.id))
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}")

    dest = (request.plan_data.get("destination") or "trip").lower().replace(" ", "-")
    filename = f"voyagerai-{dest}-plan.pdf"
    logger.info("pdf_generated", bytes=len(pdf_bytes), user_id=str(current_user.id))

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/calendar", summary="Export itinerary as iCal (.ics)")
async def export_calendar_file(
    request: CalendarExportRequest,
    current_user: User = Depends(get_current_user),
) -> StreamingResponse:
    """Generate an iCalendar file and return it directly as a download."""
    try:
        ical_bytes = _build_ical(request.plan_data)
    except Exception as exc:
        logger.error("ical_generation_failed", error=str(exc), user_id=str(current_user.id))
        raise HTTPException(status_code=500, detail=f"Calendar generation failed: {exc}")

    dest = (request.plan_data.get("destination") or "trip").lower().replace(" ", "-")
    filename = f"voyagerai-{dest}-itinerary.ics"
    logger.info("ical_generated", user_id=str(current_user.id))

    return StreamingResponse(
        io.BytesIO(ical_bytes),
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/email", response_model=ExportJobResponse, summary="Email trip plan")
async def enqueue_email(
    request: EmailExportRequest,
    current_user: User = Depends(get_current_user),
) -> ExportJobResponse:
    """Send the travel plan to an email address (requires SMTP_ENABLED=true)."""
    from app.tasks.notification_tasks import send_email
    task = send_email.apply_async(
        kwargs=dict(
            to_email=str(request.to_email),
            subject=request.subject,
            plan_data=request.plan_data,
            pdf_task_id=None,
        ),
    )
    logger.info("email_enqueued", task_id=task.id, to=str(request.to_email))
    return ExportJobResponse(
        task_id=task.id,
        status="pending",
        message=f"Email queued for {request.to_email}.",
    )
