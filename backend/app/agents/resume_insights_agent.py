from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from loguru import logger

from app.agents.base_agent import create_base_llm


async def generate_resume_insights(resume_text: str) -> dict:
    """
    Generate key insights from resume text using LLM.
    Insights include: strengths, weaknesses, suggested job roles.
    """
    try:
        prompt = PromptTemplate.from_template("""
You are a professional resume analyst with 10+ years of experience in HR and talent acquisition.

Analyze this resume text and provide structured insights in JSON format:

{{
    "strengths": ["strength1", "strength2", "strength3"],
    "weaknesses": ["weakness1", "weakness2", "weakness3"],
    "suggested_roles": ["role1", "role2", "role3"],
    "experience_level": "junior|mid|senior|executive",
    "key_skills": ["skill1", "skill2", "skill3", "skill4", "skill5"],
    "industry_fit": ["industry1", "industry2", "industry3"],
    "improvement_suggestions": ["suggestion1", "suggestion2", "suggestion3"]
}}

Focus on:
- Technical and soft skills demonstrated
- Career progression and achievements
- Areas for professional development
- Best-fit job roles based on experience
- Industry alignment based on background

Resume Text:
{resume_text}

Provide only the JSON response, no additional text.
""")
        
        llm = create_base_llm(temperature=0.3)  # Lower temperature for more structured output
        chain = LLMChain(prompt=prompt, llm=llm)
        
        result = await chain.arun({"resume_text": resume_text[:4000]})  # Limit text length
        
        # Try to parse as JSON, fall back to text if parsing fails
        try:
            import json
            parsed_result = json.loads(result)
            return parsed_result
        except json.JSONDecodeError:
            logger.warning("Failed to parse LLM response as JSON, returning raw text")
            return {"raw_insights": result}
            
    except Exception as e:
        logger.error(f"Error generating resume insights: {str(e)}")
        return {
            "error": "Failed to generate insights",
            "strengths": ["Unable to analyze"],
            "weaknesses": ["Analysis unavailable"],
            "suggested_roles": ["Data analysis required"],
            "experience_level": "unknown",
            "key_skills": [],
            "industry_fit": [],
            "improvement_suggestions": ["Please try again later"]
        } 