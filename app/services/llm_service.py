"""
LLM integration service using Anthropic Claude API.
Responsible for sending resume text to Claude and parsing the structured response.
"""
import json
import os
from typing import Any

import anthropic
from loguru import logger

from app.models import (
    Certification,
    ContactInfo,
    Education,
    ParsedResume,
    Skills,
    WorkExperience,
)


EXTRACTION_PROMPT = """You are an expert resume parser. Extract all relevant information from the resume text below.

Return ONLY a valid JSON object with this exact structure (use null for missing fields, empty arrays [] for missing lists):

{{
  "contact_info": {{
    "name": "full name",
    "email": "email address",
    "phone": "phone number",
    "location": "city, state/country",
    "linkedin": "linkedin URL or null",
    "github": "github URL or null",
    "website": "personal website or null"
  }},
  "professional_summary": "summary or objective text, or null",
  "work_experience": [
    {{
      "company": "company name",
      "role": "job title",
      "start_date": "start date",
      "end_date": "end date or 'Present'",
      "duration": "e.g. 2 years 3 months",
      "responsibilities": ["responsibility 1", "responsibility 2"]
    }}
  ],
  "education": [
    {{
      "degree": "degree name",
      "institution": "university/college name",
      "year": "graduation year",
      "field_of_study": "major/field",
      "gpa": "GPA if mentioned, else null"
    }}
  ],
  "skills": {{
    "technical": ["skill1", "skill2"],
    "soft": ["skill1", "skill2"],
    "languages": ["language1"],
    "tools": ["tool1", "tool2"]
  }},
  "certifications": [
    {{
      "name": "certification name",
      "issuer": "issuing organisation",
      "year": "year obtained"
    }}
  ]
}}

Resume text:
---
{resume_text}
---

Return only the JSON. No explanation, no markdown fences."""


class LLMService:
    """Service for interacting with the Anthropic Claude API."""

    def __init__(self) -> None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY environment variable is not set. "
                "Please add it to your .env file."
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = "claude-opus-4-20250514"
        logger.info(f"LLMService initialised with model: {self.model}")

    def extract_resume_data(self, resume_text: str, document_id: str, filename: str) -> ParsedResume:
        """
        Send resume text to Claude and parse the structured JSON response.

        Args:
            resume_text: Raw text extracted from the resume file.
            document_id: Unique ID for this document.
            filename: Original filename of the uploaded resume.

        Returns:
            ParsedResume object with all extracted fields.

        Raises:
            ValueError: If the LLM returns malformed JSON.
            anthropic.APIError: On API-level errors.
        """
        logger.info(f"[{document_id}] Sending resume to Claude for extraction ({len(resume_text)} chars)")

        prompt = EXTRACTION_PROMPT.format(resume_text=resume_text[:12000])  # stay within context

        message = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}],
        )

        raw_response = message.content[0].text.strip()
        logger.debug(f"[{document_id}] Raw LLM response length: {len(raw_response)} chars")

        parsed_data = self._parse_llm_response(raw_response, document_id)

        resume = ParsedResume(
            document_id=document_id,
            filename=filename,
            raw_text_length=len(resume_text),
            contact_info=ContactInfo(**parsed_data.get("contact_info", {})) if parsed_data.get("contact_info") else None,
            professional_summary=parsed_data.get("professional_summary"),
            work_experience=[
                WorkExperience(**exp)
                for exp in parsed_data.get("work_experience", [])
            ],
            education=[
                Education(**edu)
                for edu in parsed_data.get("education", [])
            ],
            skills=Skills(**parsed_data.get("skills", {})) if parsed_data.get("skills") else None,
            certifications=[
                Certification(**cert)
                for cert in parsed_data.get("certifications", [])
            ],
        )

        logger.info(f"[{document_id}] Extraction complete — found {len(resume.work_experience)} jobs, "
                    f"{len(resume.education)} education entries")
        return resume

    def _parse_llm_response(self, raw_response: str, document_id: str) -> dict[str, Any]:
        """
        Safely parse JSON from the LLM response.

        Args:
            raw_response: Raw string returned by the LLM.
            document_id: Used for logging context.

        Returns:
            Parsed dictionary.

        Raises:
            ValueError: If JSON cannot be parsed.
        """
        # Strip accidental markdown fences if the model adds them
        clean = raw_response
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
            clean = clean.strip()
        if clean.endswith("```"):
            clean = clean[:-3].strip()

        try:
            data = json.loads(clean)
            logger.debug(f"[{document_id}] JSON parsed successfully")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"[{document_id}] Failed to parse LLM JSON: {e}")
            raise ValueError(f"LLM returned invalid JSON: {e}") from e
