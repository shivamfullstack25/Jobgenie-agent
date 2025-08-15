import asyncio
from pathlib import Path

from sqlmodel import Session, select
from tqdm import tqdm

from app.core.database import get_engine
from app.models.resume import Resume, ResumeMetadata
from app.services.parsing.enrich_llm import enrich_with_llm_async
from app.services.parsing.normalizer import normalize_skills
from app.services.parsing.parser import heuristic_parse
from app.services.parsing.text_extraction import detect_file_type, extract_text


async def reparse_all():
    """Reparse all non-deleted resumes with updated parsing logic."""
    engine = get_engine()
    with Session(engine) as session:
        # Get all non-deleted resumes
        results = session.exec(select(Resume).where(not Resume.deleted)).all()
        
        for resume in tqdm(results, desc="Reparsing resumes"):
            try:
                # Extract text from stored file
                file_path = Path(resume.stored_path)
                if not file_path.is_absolute():
                    # Assume relative to storage directory
                    from app.core.config import get_settings
                    settings = get_settings()
                    file_path = Path(settings.STORAGE_DIR) / file_path
                
                if not file_path.exists():
                    print(f"Warning: File not found for resume {resume.id}: {file_path}")
                    continue
                
                file_type = detect_file_type(resume.original_filename, resume.content_type)
                text = extract_text(file_path, file_type)
                
                # Parse metadata using heuristics
                heuristics = heuristic_parse(text)
                
                # Enrich with async LLM (currently just a delay)
                enriched = await enrich_with_llm_async(text, heuristics)
                
                # Update or create metadata
                meta = session.exec(
                    select(ResumeMetadata).where(ResumeMetadata.resume_id == resume.id)
                ).first()
                
                # Convert skills list to comma-separated string if needed
                skills_str = enriched.get("skills")
                if isinstance(skills_str, list):
                    skills_str = ",".join(normalize_skills(skills_str))
                elif skills_str:
                    # Normalize existing string skills
                    skills_list = [s.strip() for s in skills_str.split(",") if s.strip()]
                    skills_str = ",".join(normalize_skills(skills_list))
                
                if meta:
                    # Update existing metadata
                    meta.full_text = text
                    meta.name = enriched.get("name")
                    meta.email = enriched.get("email")
                    meta.phone = enriched.get("phone")
                    meta.location = enriched.get("location")
                    meta.years_experience = enriched.get("years_experience")
                    meta.education = enriched.get("education")
                    meta.skills = skills_str
                else:
                    # Create new metadata
                    meta = ResumeMetadata(
                        resume_id=resume.id,
                        full_text=text,
                        name=enriched.get("name"),
                        email=enriched.get("email"),
                        phone=enriched.get("phone"),
                        location=enriched.get("location"),
                        years_experience=enriched.get("years_experience"),
                        education=enriched.get("education"),
                        skills=skills_str,
                    )
                    session.add(meta)
                
                session.commit()
                
            except Exception as e:
                print(f"Error reparsing resume {resume.id}: {str(e)}")
                continue


if __name__ == "__main__":
    asyncio.run(reparse_all()) 