"""
Pydantic models for request/response validation.
"""
from typing import Optional
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    """Contact information extracted from resume."""

    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    website: Optional[str] = None


class WorkExperience(BaseModel):
    """A single work experience entry."""

    company: Optional[str] = None
    role: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration: Optional[str] = None
    responsibilities: list[str] = Field(default_factory=list)


class Education(BaseModel):
    """A single education entry."""

    degree: Optional[str] = None
    institution: Optional[str] = None
    year: Optional[str] = None
    field_of_study: Optional[str] = None
    gpa: Optional[str] = None


class Certification(BaseModel):
    """A single certification entry."""

    name: Optional[str] = None
    issuer: Optional[str] = None
    year: Optional[str] = None


class Skills(BaseModel):
    """Skills extracted from resume."""

    technical: list[str] = Field(default_factory=list)
    soft: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)


class ParsedResume(BaseModel):
    """Full parsed resume data."""

    document_id: str
    filename: str
    contact_info: Optional[ContactInfo] = None
    professional_summary: Optional[str] = None
    work_experience: list[WorkExperience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    skills: Optional[Skills] = None
    certifications: list[Certification] = Field(default_factory=list)
    raw_text_length: int = 0


class UploadResponse(BaseModel):
    """Response returned after uploading and parsing a resume."""

    document_id: str
    message: str
    resume: ParsedResume


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: Optional[str] = None
