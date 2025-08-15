from pathlib import Path
from typing import Literal


def detect_file_type(filename: str, content_type: str) -> Literal["pdf", "docx", "txt", "other"]:
    """Detect file type based on filename extension and content type."""
    filename_lower = filename.lower()
    
    if filename_lower.endswith('.pdf') or 'pdf' in content_type.lower():
        return "pdf"
    elif filename_lower.endswith('.docx') or 'docx' in content_type.lower():
        return "docx"
    elif filename_lower.endswith('.txt') or 'text' in content_type.lower():
        return "txt"
    else:
        return "other"


def extract_text(path: Path, file_type: str) -> str:
    """
    Extract text from various file formats.
    
    Args:
        path: Path to the file
        file_type: Type of file (pdf, docx, txt, other)
        
    Returns:
        Extracted and normalized text
    """
    try:
        if file_type == "pdf":
            return _extract_pdf_text(path)
        elif file_type == "docx":
            return _extract_docx_text(path)
        elif file_type == "txt":
            return _extract_txt_text(path)
        else:
            # Try to read as text file
            return _extract_txt_text(path)
    except Exception as e:
        raise ValueError(f"Failed to extract text from {file_type} file: {str(e)}") from e


def _extract_pdf_text(path: Path) -> str:
    """Extract text from PDF using pdfminer.six."""
    from pdfminer.high_level import extract_text as pdf_extract_text
    
    text = pdf_extract_text(str(path))
    return _normalize_text(text)


def _extract_docx_text(path: Path) -> str:
    """Extract text from DOCX using python-docx."""
    from docx import Document
    
    doc = Document(str(path))
    paragraphs = [paragraph.text for paragraph in doc.paragraphs]
    text = '\n'.join(paragraphs)
    return _normalize_text(text)


def _extract_txt_text(path: Path) -> str:
    """Extract text from plain text file."""
    try:
        # Try UTF-8 first
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        # Fallback to latin-1
        text = path.read_text(encoding='latin-1')
    
    return _normalize_text(text)


def _normalize_text(text: str) -> str:
    """
    Normalize text by:
    - Replacing Windows \r\n with \n
    - Collapsing >2 blank lines into exactly 2
    - Stripping trailing spaces per line
    """
    # Replace Windows line endings
    text = text.replace('\r\n', '\n')
    
    # Strip trailing spaces from each line
    lines = [line.rstrip() for line in text.split('\n')]
    
    # Collapse multiple blank lines into exactly 2
    normalized_lines = []
    blank_count = 0
    
    for line in lines:
        if line == '':
            blank_count += 1
            if blank_count <= 2:
                normalized_lines.append(line)
        else:
            blank_count = 0
            normalized_lines.append(line)
    
    return '\n'.join(normalized_lines) 