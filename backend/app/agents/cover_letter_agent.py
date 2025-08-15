from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from loguru import logger

from app.agents.base_agent import create_base_llm


async def generate_cover_letter(resume_text: str, job_description: str, user_name: str = None) -> str:
    """
    Generate a tailored cover letter for the given job description.
    """
    try:
        prompt = PromptTemplate.from_template("""
You are a professional career counselor specializing in cover letter writing.

Create a compelling, personalized cover letter that:
1. Opens with enthusiasm for the specific role and company
2. Highlights 2-3 most relevant experiences from the resume
3. Demonstrates knowledge of the company/role requirements
4. Shows personality while maintaining professionalism
5. Closes with a strong call to action

Guidelines:
- Keep it to 3-4 paragraphs
- Use active voice and specific examples
- Avoid generic phrases
- Match the tone to the company culture (if discernible)
- Include quantifiable achievements when possible

Candidate's Resume:
{resume_text}

Job Description:
{job_description}

Candidate Name: {user_name}

Write a professional cover letter that would make this candidate stand out.
""")
        
        llm = create_base_llm(temperature=0.7)  # Higher temperature for creative writing
        chain = LLMChain(prompt=prompt, llm=llm)
        
        # Extract user name from resume if not provided
        if not user_name:
            # Simple name extraction from first line of resume
            lines = resume_text.strip().split('\n')
            if lines:
                first_line = lines[0].strip()
                # Basic heuristic: if first line is short and doesn't contain common resume words
                if len(first_line) < 50 and not any(word in first_line.lower() for word in ['resume', 'cv', 'phone', 'email', '@']):
                    user_name = first_line
                else:
                    user_name = "[Your Name]"
            else:
                user_name = "[Your Name]"
        
        cover_letter = await chain.arun({
            "resume_text": resume_text[:3000],  # Limit resume text
            "job_description": job_description[:2000],  # Limit job description
            "user_name": user_name
        })
        
        return cover_letter.strip()
        
    except Exception as e:
        logger.error(f"Error generating cover letter: {str(e)}")
        return f"""Dear Hiring Manager,

I am writing to express my strong interest in the position described in your job posting. Based on my background and experience outlined in my resume, I believe I would be a valuable addition to your team.

[This cover letter could not be automatically generated due to a technical issue. Please try again or create one manually using the job description and your resume as reference.]

My experience and skills align well with your requirements, and I am excited about the opportunity to contribute to your organization's success.

Thank you for your consideration. I look forward to hearing from you.

Sincerely,
{user_name or "[Your Name]"}"""


async def generate_cover_letter_variations(resume_text: str, job_description: str, num_variations: int = 3) -> list[str]:
    """
    Generate multiple cover letter variations for A/B testing.
    """
    variations = []
    
    styles = [
        "professional and formal",
        "enthusiastic and personable", 
        "concise and results-focused"
    ]
    
    for i in range(min(num_variations, len(styles))):
        try:
            style = styles[i]
            
            prompt = PromptTemplate.from_template("""
You are a professional career counselor. Create a cover letter in a {style} style.

Resume:
{resume_text}

Job Description:
{job_description}

Generate a {style} cover letter that highlights the candidate's fit for this role.
""")
            
            llm = create_base_llm(temperature=0.8)
            chain = LLMChain(prompt=prompt, llm=llm)
            
            variation = await chain.arun({
                "resume_text": resume_text[:3000],
                "job_description": job_description[:2000],
                "style": style
            })
            
            variations.append(variation.strip())
            
        except Exception as e:
            logger.error(f"Error generating cover letter variation {i+1}: {str(e)}")
            variations.append(f"Cover letter variation {i+1} could not be generated.")
    
    return variations 