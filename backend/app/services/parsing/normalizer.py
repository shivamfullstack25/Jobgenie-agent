import re


def normalize_skills(skills: list[str]) -> list[str]:
    """
    Deduplicate and standardize skills:
    - Lowercase
    - Strip spaces
    - Title-case if all lowercase
    """
    seen = set()
    normalized = []
    for s in skills:
        clean = s.strip().lower()
        if clean and clean not in seen:
            seen.add(clean)
            normalized.append(clean.title())
    return normalized


def normalize_text(text: str) -> str:
    """
    Normalize text by replacing non-breaking spaces and unusual unicode.
    """
    # Replace non-breaking spaces with regular spaces
    text = text.replace('\u00a0', ' ')
    text = text.replace('\u202f', ' ')
    text = text.replace('\u2009', ' ')
    
    # Replace other common unicode spaces
    text = text.replace('\u2000', ' ')
    text = text.replace('\u2001', ' ')
    text = text.replace('\u2002', ' ')
    text = text.replace('\u2003', ' ')
    text = text.replace('\u2004', ' ')
    text = text.replace('\u2005', ' ')
    text = text.replace('\u2006', ' ')
    text = text.replace('\u2007', ' ')
    text = text.replace('\u2008', ' ')
    
    return text


def normalize_phone(phone: str) -> str:
    """
    Normalize phone number: keep +, digits, spaces.
    """
    # Keep only digits, +, spaces, parentheses, and dashes
    cleaned = re.sub(r'[^\d\s+()-]', '', phone)
    # Replace multiple spaces with single space
    cleaned = re.sub(r'\s+', ' ', cleaned)
    return cleaned.strip()


def normalize_email(email: str) -> str:
    """
    Normalize email to lowercase.
    """
    return email.strip().lower() 