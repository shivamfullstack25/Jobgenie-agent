import re
from typing import Any

from .normalizer import normalize_email, normalize_phone, normalize_text, normalize_skills
from .regex_patterns import (
    EDU_KEYWORDS,
    EMAIL_RE,
    LOCATION_HINT_WORDS,
    PHONE_CLEANUP_RE,
    PHONE_RE,
    SKILL_SPLIT_RE,
    YEAR_EXPERIENCE_RE,
)


def heuristic_parse(text: str) -> dict[str, Any]:
    """
    Extract rudimentary fields from resume text using heuristics.
    
    Returns dict with keys matching ResumeMetadata columns (except full_text).
    """
    # Normalize text and cap at 50,000 chars
    text = normalize_text(text)[:50000]
    lines = text.split('\n')
    
    # Extract email
    email = _extract_email(text)
    
    # Extract phone
    phone = _extract_phone(text)
    
    # Extract name (first non-empty line shorter than 60 chars without digits)
    name = _extract_name(lines)
    
    # Extract years of experience
    years_experience = _extract_years_experience(text)
    
    # Extract skills
    skills = _extract_skills(text, lines)
    
    # Extract education
    education = _extract_education(lines)
    
    # Extract location
    location = _extract_location(lines)
    
    return {
        "name": name,
        "email": email,
        "phone": phone,
        "location": location,
        "years_experience": years_experience,
        "education": education,
        "skills": skills
    }


def _extract_email(text: str) -> str | None:
    """Extract first valid email address."""
    matches = EMAIL_RE.findall(text)
    if matches:
        # Validate with email-validator
        try:
            from email_validator import validate_email
            email = validate_email(matches[0])
            return normalize_email(email.email)
        except Exception:
            return normalize_email(matches[0])  # Return first match if validation fails
    return None


def _extract_phone(text: str) -> str | None:
    """Extract and clean first phone number."""
    matches = PHONE_RE.findall(text)
    if matches:
        phone = matches[0]
        return normalize_phone(phone)
    return None


def _extract_name(lines: list[str]) -> str | None:
    """Extract name from first suitable line."""
    for line in lines:
        line = line.strip()
        if (line and 
            len(line) < 60 and 
            not any(char.isdigit() for char in line) and
            not EMAIL_RE.search(line) and
            not PHONE_RE.search(line)):
            return line
    return None


def _extract_years_experience(text: str) -> float | None:
    """Extract maximum years of experience mentioned."""
    matches = YEAR_EXPERIENCE_RE.findall(text)
    if matches:
        years = [int(match) for match in matches]
        return float(max(years))
    return None


def _extract_skills(text: str, lines: list[str]) -> list[str] | None:
    """Extract skills from skills section or return None."""
    # Find line containing "Skills" (case-insensitive)
    skills_line_idx = None
    for i, line in enumerate(lines):
        if 'skills' in line.lower():
            skills_line_idx = i
            break
    
    if skills_line_idx is not None:
        # Get skills from this line and potentially next few lines
        skills_text = lines[skills_line_idx]
        
        # Remove "Skills:" prefix
        skills_text = re.sub(r'^.*?skills\s*:?\s*', '', skills_text, flags=re.IGNORECASE)
        
        # If current line has little content, check next lines
        if len(skills_text.strip()) < 10 and skills_line_idx + 1 < len(lines):
            skills_text += ' ' + lines[skills_line_idx + 1]
        
        # Split by delimiters
        skills = SKILL_SPLIT_RE.split(skills_text)
        skills = [skill.strip() for skill in skills if skill.strip()]
        
        if skills:
            return normalize_skills(skills)
    
    return None


def _extract_education(lines: list[str]) -> str | None:
    """Extract first line containing education keywords."""
    edu_pattern = re.compile('|'.join(EDU_KEYWORDS), re.IGNORECASE)
    
    for line in lines:
        if edu_pattern.search(line):
            return line.strip()
    return None


def _extract_location(lines: list[str]) -> str | None:
    """Extract location from lines containing location hints."""
    for line in lines:
        for hint in LOCATION_HINT_WORDS:
            if hint.lower() in line.lower():
                return line.strip()
    
    # Fallback: look for common location patterns (City, State/Country)
    location_pattern = re.compile(r'\b[A-Z][a-z]+,\s*[A-Z][a-z]+\b')
    for line in lines:
        if location_pattern.search(line):
            return line.strip()
    
    return None 