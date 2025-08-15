"""
Resume parsing and analysis API endpoints
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Request
from pydantic import BaseModel, Field
import tempfile
import os
from loguru import logger

from app.services.crewai_service import CrewAIService


router = APIRouter()


class ResumeParseRequest(BaseModel):
    """Request model for resume parsing"""
    file_content: Optional[str] = None
    file_type: str = Field(default="pdf", description="File type: pdf, docx, txt")


class ResumeAnalysisRequest(BaseModel):
    """Request model for resume analysis"""
    resume_text: str = Field(..., description="Resume text content")
    job_description: Optional[str] = Field(default="", description="Target job description")


class ResumeParseResponse(BaseModel):
    """Response model for resume parsing"""
    success: bool
    text: Optional[str] = None
    metadata: Optional[dict] = None
    error: Optional[str] = None


class ResumeAnalysisResponse(BaseModel):
    """Response model for resume analysis"""
    success: bool
    analysis: Optional[str] = None
    score: Optional[int] = None
    error: Optional[str] = None


def get_crewai_service(request: Request) -> CrewAIService:
    """Dependency to get CrewAI service"""
    return request.app.state.crewai_service


@router.post("/parse_resume", response_model=ResumeParseResponse)
async def parse_resume_file(
    file: UploadFile = File(...),
    crewai_service: CrewAIService = Depends(get_crewai_service)
):
    """
    Parse resume file and extract text content
    """
    try:
        # Validate file type
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        file_extension = file.filename.split('.')[-1].lower()
        if file_extension not in ['pdf', 'docx', 'doc', 'txt']:
            raise HTTPException(
                status_code=400, 
                detail="Unsupported file type. Supported: PDF, DOCX, DOC, TXT"
            )
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_extension}') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Parse the file based on type
            text = await _extract_text_from_file(temp_file_path, file_extension)
            
            if not text:
                raise HTTPException(status_code=400, detail="Could not extract text from file")
            
            # Extract basic metadata
            metadata = _extract_resume_metadata(text)
            
            logger.info(f"Successfully parsed resume: {file.filename}")
            
            return ResumeParseResponse(
                success=True,
                text=text,
                metadata=metadata
            )
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resume parsing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Resume parsing failed: {str(e)}")


@router.post("/parse_resume_text", response_model=ResumeParseResponse)
async def parse_resume_text(
    request: ResumeParseRequest,
    crewai_service: CrewAIService = Depends(get_crewai_service)
):
    """
    Parse resume from text content
    """
    try:
        if not request.file_content:
            raise HTTPException(status_code=400, detail="No text content provided")
        
        # Extract metadata from text
        metadata = _extract_resume_metadata(request.file_content)
        
        logger.info("Successfully parsed resume from text")
        
        return ResumeParseResponse(
            success=True,
            text=request.file_content,
            metadata=metadata
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resume text parsing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Resume text parsing failed: {str(e)}")


@router.post("/analyze_resume", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    request: ResumeAnalysisRequest,
    crewai_service: CrewAIService = Depends(get_crewai_service)
):
    """
    Analyze resume and provide detailed insights
    """
    try:
        if not request.resume_text.strip():
            raise HTTPException(status_code=400, detail="Resume text cannot be empty")
        
        # Use CrewAI service to analyze resume
        result = await crewai_service.analyze_resume(
            resume_text=request.resume_text,
            job_description=request.job_description
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("error", "Analysis failed"))
        
        logger.info("Successfully analyzed resume")
        
        return ResumeAnalysisResponse(
            success=True,
            analysis=result["analysis"],
            score=result.get("score")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resume analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Resume analysis failed: {str(e)}")


async def _extract_text_from_file(file_path: str, file_type: str) -> Optional[str]:
    """Extract text from uploaded file"""
    try:
        if file_type == 'txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        
        elif file_type == 'pdf':
            try:
                from pdfminer.high_level import extract_text
                return extract_text(file_path)
            except ImportError:
                raise HTTPException(status_code=500, detail="PDF processing not available")
        
        elif file_type in ['docx', 'doc']:
            try:
                from docx import Document
                doc = Document(file_path)
                text = []
                for paragraph in doc.paragraphs:
                    text.append(paragraph.text)
                return '\n'.join(text)
            except ImportError:
                raise HTTPException(status_code=500, detail="DOCX processing not available")
        
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_type}")
    
    except Exception as e:
        logger.error(f"Text extraction failed: {e}")
        return None


def _extract_resume_metadata(text: str) -> dict:
    """Extract basic metadata from resume text"""
    import re
    
    metadata = {
        "word_count": len(text.split()),
        "character_count": len(text),
        "has_email": bool(re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)),
        "has_phone": bool(re.search(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', text)),
        "sections": [],
        "skills": [],
        "experience_years": None
    }
    
    # Identify common resume sections
    section_patterns = {
        "experience": r'\b(experience|work history|employment)\b',
        "education": r'\b(education|academic|degree)\b',
        "skills": r'\b(skills|competencies|proficiencies)\b',
        "summary": r'\b(summary|objective|profile)\b',
        "projects": r'\b(projects|portfolio)\b',
        "certifications": r'\b(certifications|certificates)\b'
    }
    
    text_lower = text.lower()
    for section, pattern in section_patterns.items():
        if re.search(pattern, text_lower):
            metadata["sections"].append(section)
    
    # Extract common technical skills
    common_skills = [
        "python", "javascript", "java", "sql", "aws", "docker", "kubernetes",
        "react", "node.js", "git", "linux", "machine learning", "data analysis"
    ]
    
    for skill in common_skills:
        if skill.lower() in text_lower:
            metadata["skills"].append(skill)
    
    # Try to extract years of experience
    experience_match = re.search(r'(\d+)\+?\s*years?\s*(of\s*)?(experience|exp)', text_lower)
    if experience_match:
        metadata["experience_years"] = int(experience_match.group(1))
    
    return metadata 