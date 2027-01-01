"""Pydantic response models — these make the OpenAPI docs (/docs) actually
useful and give us a validated shape instead of returning raw dicts."""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class RootResponse(BaseModel):
    platform: str
    system: str
    status: str
    api_key_configured: bool
    endpoints: Dict[str, Any]


class HealthResponse(BaseModel):
    status: str
    gemini_api_active: bool
    extraction_mode: str
    storage: Dict[str, bool]


class ChecksModel(BaseModel):
    model_config = {"extra": "allow"}


class VerificationResult(BaseModel):
    verified: bool
    status: str
    reason: Optional[str] = None
    extracted_details: Dict[str, Any]
    portal_details: Optional[Dict[str, Any]] = None
    checks: Dict[str, bool]
    remarks: Optional[List[str]] = None


class UnifiedBidReport(BaseModel):
    overall_status: str
    is_compliant: bool
    reasons: List[str]
    document_status: Dict[str, str]
    cross_document_checks: Dict[str, Any]
    details: Dict[str, Optional[Dict[str, Any]]]


class ErrorResponse(BaseModel):
    detail: str
