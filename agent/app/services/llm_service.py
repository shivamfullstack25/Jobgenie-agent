"""
LLM Service for Agent
Manages language model interactions with environment-based configuration
"""

from typing import Dict, Any, Optional, List
from langchain.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage
from langchain.callbacks import get_openai_callback
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class LLMService:
    """Language Model Service with environment configuration"""
    
    def __init__(self):
        # Initialize OpenAI LLM with environment configuration
        self.llm = ChatOpenAI(
            openai_api_key=settings.openai_api_key,
            model_name=settings.openai_model,
            temperature=settings.openai_temperature,
            max_tokens=settings.openai_max_tokens,
            request_timeout=settings.openai_timeout,
            verbose=settings.langchain_verbose,
            max_retries=settings.langchain_max_retries,
        )
        
        # Alternative LLMs (if configured)
        self.anthropic_llm = None
        self.google_llm = None
        self.mistral_llm = None
        
        # Initialize alternative LLMs if API keys are provided
        self._init_alternative_llms()
        
        logger.info(f"LLM Service initialized with model: {settings.openai_model}")
    
    def _init_alternative_llms(self):
        """Initialize alternative LLM providers if configured"""
        try:
            # Anthropic Claude
            if settings.anthropic_api_key:
                from langchain.chat_models import ChatAnthropic
                self.anthropic_llm = ChatAnthropic(
                    anthropic_api_key=settings.anthropic_api_key,
                    model="claude-3-sonnet-20240229",
                    verbose=settings.langchain_verbose,
                )
                logger.info("Anthropic Claude LLM initialized")
        except ImportError:
            logger.warning("Anthropic LLM not available (missing dependency)")
        
        try:
            # Google AI
            if settings.google_ai_api_key:
                from langchain.chat_models import ChatGooglePalm
                self.google_llm = ChatGooglePalm(
                    google_api_key=settings.google_ai_api_key,
                    verbose=settings.langchain_verbose,
                )
                logger.info("Google AI LLM initialized")
        except ImportError:
            logger.warning("Google AI LLM not available (missing dependency)")
    
    async def generate_response(
        self, 
        messages: List[Dict[str, str]], 
        system_prompt: str = None,
        provider: str = "openai"
    ) -> Dict[str, Any]:
        """Generate LLM response with token tracking"""
        
        # Select LLM provider
        llm = self._get_llm_provider(provider)
        
        # Prepare messages
        formatted_messages = self._format_messages(messages, system_prompt)
        
        try:
            # Generate response with token tracking
            with get_openai_callback() as cb:
                response = await llm.agenerate([formatted_messages])
                
                result = {
                    "response": response.generations[0][0].text,
                    "usage": {
                        "prompt_tokens": cb.prompt_tokens,
                        "completion_tokens": cb.completion_tokens,
                        "total_tokens": cb.total_tokens,
                        "total_cost": cb.total_cost,
                    },
                    "model": settings.openai_model,
                    "provider": provider,
                }
                
                if settings.debug:
                    logger.debug(f"LLM Response: {result}")
                
                return result
                
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise
    
    def _get_llm_provider(self, provider: str):
        """Get LLM provider instance"""
        providers = {
            "openai": self.llm,
            "anthropic": self.anthropic_llm,
            "google": self.google_llm,
            "mistral": self.mistral_llm,
        }
        
        llm = providers.get(provider)
        if not llm:
            if provider == "openai":
                raise ValueError("OpenAI LLM not initialized")
            else:
                logger.warning(f"Provider {provider} not available, falling back to OpenAI")
                return self.llm
        
        return llm
    
    def _format_messages(self, messages: List[Dict[str, str]], system_prompt: str = None) -> List:
        """Format messages for LangChain"""
        formatted = []
        
        # Add system prompt if provided
        if system_prompt:
            formatted.append(SystemMessage(content=system_prompt))
        
        # Add conversation messages
        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")
            
            if role == "user":
                formatted.append(HumanMessage(content=content))
            elif role == "assistant":
                formatted.append(AIMessage(content=content))
            elif role == "system":
                formatted.append(SystemMessage(content=content))
        
        return formatted
    
    async def analyze_resume(self, resume_content: str) -> Dict[str, Any]:
        """Analyze resume content using LLM"""
        system_prompt = """
        You are an expert resume analyzer and career coach. Analyze the provided resume content and extract:
        1. Personal information (name, contact details)
        2. Skills (technical and soft skills)
        3. Work experience with details
        4. Education background
        5. Achievements and quantifiable results
        6. Areas for improvement
        7. Overall assessment and recommendations
        
        Provide detailed, actionable feedback in JSON format.
        """
        
        messages = [
            {"role": "user", "content": f"Please analyze this resume:\n\n{resume_content}"}
        ]
        
        return await self.generate_response(messages, system_prompt)
    
    async def generate_cover_letter(
        self, 
        resume_data: Dict[str, Any], 
        job_description: str,
        company_name: str,
        position_title: str,
        tone: str = "professional"
    ) -> Dict[str, Any]:
        """Generate tailored cover letter"""
        
        system_prompt = f"""
        You are an expert cover letter writer. Create a compelling, tailored cover letter based on:
        - The candidate's resume data
        - The specific job description
        - The company and position
        
        Use a {tone} tone and ensure the letter:
        1. Highlights relevant experience and skills
        2. Shows understanding of the company and role
        3. Demonstrates value proposition
        4. Includes specific examples and achievements
        5. Has a strong opening and closing
        
        Keep it concise (250-400 words) and professional.
        """
        
        messages = [
            {
                "role": "user", 
                "content": f"""
                Create a cover letter for:
                
                Position: {position_title}
                Company: {company_name}
                
                Job Description:
                {job_description}
                
                Candidate Resume Data:
                {resume_data}
                """
            }
        ]
        
        return await self.generate_response(messages, system_prompt)
    
    async def generate_career_insights(
        self, 
        resume_data: Dict[str, Any], 
        target_role: str = None
    ) -> Dict[str, Any]:
        """Generate career insights and recommendations"""
        
        system_prompt = """
        You are a senior career advisor and industry expert. Analyze the resume data and provide:
        1. Career progression assessment
        2. Skill gap analysis
        3. Market demand insights
        4. Salary expectations
        5. Recommended next steps
        6. Learning and development suggestions
        7. Industry trends and opportunities
        
        Provide specific, actionable recommendations.
        """
        
        target_context = f" for transitioning to a {target_role} role" if target_role else ""
        
        messages = [
            {
                "role": "user", 
                "content": f"Provide career insights{target_context} based on this resume data:\n\n{resume_data}"
            }
        ]
        
        return await self.generate_response(messages, system_prompt)
    
    async def chat_response(self, message: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Generate chat response with context"""
        
        system_prompt = """
        You are JobGenie, an AI career coach and job search assistant. You help users with:
        - Resume optimization and feedback
        - Job search strategies
        - Interview preparation
        - Career development advice
        - Cover letter writing
        - Industry insights
        
        Be helpful, professional, and provide actionable advice. Use the provided context to give personalized responses.
        """
        
        context_info = ""
        if context:
            context_info = f"\n\nContext about the user:\n{context}"
        
        messages = [
            {"role": "user", "content": f"{message}{context_info}"}
        ]
        
        return await self.generate_response(messages, system_prompt)

# Global LLM service instance
llm_service = LLMService()

# Convenience functions
async def get_llm_service() -> LLMService:
    """Get LLM service instance"""
    return llm_service

def get_llm_config():
    """Get LLM configuration info (for debugging)"""
    return {
        "model": settings.openai_model,
        "temperature": settings.openai_temperature,
        "max_tokens": settings.openai_max_tokens,
        "timeout": settings.openai_timeout,
        "verbose": settings.langchain_verbose,
        "max_retries": settings.langchain_max_retries,
        "api_key_configured": bool(settings.openai_api_key),
        "anthropic_available": bool(settings.anthropic_api_key),
        "google_available": bool(settings.google_ai_api_key),
    } 