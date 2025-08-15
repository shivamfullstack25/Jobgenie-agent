"""
CrewAI Service for multi-agent AI workflows
"""

from typing import Dict, List, Any, Optional
from crewai import Agent, Task, Crew
from langchain_openai import ChatOpenAI
from loguru import logger

from ..core.config import get_settings


class CrewAIService:
    """Service for managing CrewAI agents and workflows"""
    
    def __init__(self):
        self.settings = get_settings()
        self.llm = self._initialize_llm()
        self.agents = {}
        self._setup_agents()
    
    def _initialize_llm(self) -> ChatOpenAI:
        """Initialize the language model"""
        return ChatOpenAI(
            openai_api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
            temperature=0.7
        )
    
    def _setup_agents(self):
        """Setup CrewAI agents"""
        
        # Resume Analysis Agent
        self.agents['resume_analyst'] = Agent(
            role="Senior Resume Analyst",
            goal="Analyze resumes and provide detailed insights for job seekers",
            backstory="""You are an expert resume analyst with 15+ years of experience 
            in talent acquisition and career coaching. You understand what makes a resume 
            stand out and can identify areas for improvement.""",
            llm=self.llm,
            verbose=self.settings.crewai_verbose,
            memory=self.settings.crewai_memory
        )
        
        # Cover Letter Specialist
        self.agents['cover_letter_writer'] = Agent(
            role="Professional Cover Letter Writer",
            goal="Create compelling, personalized cover letters that get results",
            backstory="""You are a professional writer specializing in cover letters 
            with a track record of helping candidates land interviews at top companies. 
            You understand how to tailor messages to specific roles and companies.""",
            llm=self.llm,
            verbose=self.settings.crewai_verbose,
            memory=self.settings.crewai_memory
        )
        
        # Job Search Specialist
        self.agents['job_searcher'] = Agent(
            role="Senior Job Search Specialist",
            goal="Find and match the best job opportunities for candidates",
            backstory="""You are an expert job search specialist who understands 
            job market trends, company cultures, and can identify perfect matches 
            between candidates and opportunities.""",
            llm=self.llm,
            verbose=self.settings.crewai_verbose,
            memory=self.settings.crewai_memory
        )
        
        # Career Coach
        self.agents['career_coach'] = Agent(
            role="Senior Career Coach",
            goal="Provide personalized career guidance and job search strategy",
            backstory="""You are an experienced career coach with deep knowledge 
            of various industries and career paths. You excel at providing actionable 
            advice to help people advance their careers.""",
            llm=self.llm,
            verbose=self.settings.crewai_verbose,
            memory=self.settings.crewai_memory
        )
    
    async def analyze_resume(self, resume_text: str, job_description: str = "") -> Dict[str, Any]:
        """Analyze resume and provide insights"""
        try:
            task = Task(
                description=f"""
                Analyze the following resume and provide detailed insights:
                
                Resume: {resume_text}
                Target Job: {job_description if job_description else "General analysis"}
                
                Provide:
                1. Overall assessment (score out of 100)
                2. Key strengths 
                3. Areas for improvement
                4. Missing skills or keywords
                5. ATS optimization suggestions
                6. Specific recommendations
                """,
                agent=self.agents['resume_analyst'],
                expected_output="Detailed resume analysis with actionable recommendations"
            )
            
            crew = Crew(
                agents=[self.agents['resume_analyst']],
                tasks=[task],
                verbose=self.settings.crewai_verbose
            )
            
            result = crew.kickoff()
            
            return {
                "success": True,
                "analysis": str(result),
                "score": self._extract_score(str(result)),
                "agent": "resume_analyst"
            }
            
        except Exception as e:
            logger.error(f"Resume analysis failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_cover_letter(self, resume_text: str, job_description: str, 
                                  company_name: str) -> Dict[str, Any]:
        """Generate personalized cover letter"""
        try:
            task = Task(
                description=f"""
                Create a compelling cover letter based on:
                
                Resume: {resume_text}
                Job Description: {job_description}
                Company: {company_name}
                
                The cover letter should:
                1. Be professionally written and engaging
                2. Highlight relevant experience from the resume
                3. Show enthusiasm for the specific role and company
                4. Be 3-4 paragraphs long
                5. Include a strong opening and closing
                """,
                agent=self.agents['cover_letter_writer'],
                expected_output="Professional cover letter tailored to the specific job and company"
            )
            
            crew = Crew(
                agents=[self.agents['cover_letter_writer']],
                tasks=[task],
                verbose=self.settings.crewai_verbose
            )
            
            result = crew.kickoff()
            
            return {
                "success": True,
                "cover_letter": str(result),
                "agent": "cover_letter_writer"
            }
            
        except Exception as e:
            logger.error(f"Cover letter generation failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def search_jobs(self, criteria: Dict[str, Any]) -> Dict[str, Any]:
        """Search and analyze job opportunities"""
        try:
            task = Task(
                description=f"""
                Based on the following job search criteria, provide recommendations:
                
                Criteria: {criteria}
                
                Provide:
                1. Job search strategy
                2. Recommended job boards and platforms
                3. Key skills to highlight
                4. Networking suggestions
                5. Timeline recommendations
                """,
                agent=self.agents['job_searcher'],
                expected_output="Comprehensive job search strategy and recommendations"
            )
            
            crew = Crew(
                agents=[self.agents['job_searcher']],
                tasks=[task],
                verbose=self.settings.crewai_verbose
            )
            
            result = crew.kickoff()
            
            return {
                "success": True,
                "recommendations": str(result),
                "agent": "job_searcher"
            }
            
        except Exception as e:
            logger.error(f"Job search failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def career_coaching(self, user_profile: Dict[str, Any], 
                            question: str) -> Dict[str, Any]:
        """Provide career coaching and guidance"""
        try:
            task = Task(
                description=f"""
                Provide career coaching for this profile and question:
                
                User Profile: {user_profile}
                Question: {question}
                
                Provide personalized, actionable career advice.
                """,
                agent=self.agents['career_coach'],
                expected_output="Personalized career coaching advice"
            )
            
            crew = Crew(
                agents=[self.agents['career_coach']],
                tasks=[task],
                verbose=self.settings.crewai_verbose
            )
            
            result = crew.kickoff()
            
            return {
                "success": True,
                "advice": str(result),
                "agent": "career_coach"
            }
            
        except Exception as e:
            logger.error(f"Career coaching failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _extract_score(self, analysis: str) -> Optional[int]:
        """Extract numeric score from analysis text"""
        import re
        score_match = re.search(r'(\d{1,3})\s*(?:out of 100|/100|\%)', analysis)
        if score_match:
            return int(score_match.group(1))
        return None 