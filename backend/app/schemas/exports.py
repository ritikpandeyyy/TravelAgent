from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field, EmailStr


class PdfExportRequest(BaseModel):
    trip_id: str | None = None
    plan_data: dict[str, Any] = Field(description="Full plan data returned from /api/plan")


class CalendarExportRequest(BaseModel):
    trip_id: str | None = None
    plan_data: dict[str, Any]


class EmailExportRequest(BaseModel):
    to_email: EmailStr
    subject: str = "Your VoyagerAI Travel Plan"
    trip_id: str | None = None
    plan_data: dict[str, Any]
    attach_pdf: bool = Field(default=False, description="Generate and attach a PDF copy")


class ExportJobResponse(BaseModel):
    task_id: str
    status: str          # pending | started | done | failed
    message: str = ""


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str          # pending | started | success | failure | retry
    result: dict[str, Any] | None = None
    error: str | None = None
