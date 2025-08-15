"""
Chat Agent API for JobGenie - AI-powered career guidance and conversation.

This module provides a conversational AI interface that leverages user's resume,
job preferences, and activity history to provide personalized career guidance.

REFACTORED: Now uses Agent Microservice via REST API instead of direct AI calls.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select
from pydantic import BaseModel, Field

from app.core.database import get_session
from app.core.dependencies import get_current_active_user
from app.core.config import get_settings
from app.core.logging import get_logger, log_user_action
from app.models.user import User
from app.models.user_resume import UserResume
from app.models.activity_log import UserActivityLog, ActivityType
from app.services.agent_client import get_agent_client, AgentClientError
from app.services.activity_logger import log_activity
from app.utils.retry import retry_async
from app.realtime.notifications import push_notification

logger = get_logger("jobgenie.api.chat")
settings = get_settings()

router = APIRouter(prefix="/chat", tags=["Chat Agent"])


# Request/Response Models
class ChatMessage(BaseModel):
    """Chat message request model."""
    message: str = Field(..., min_length=1, max_length=2000, description="User's message to the AI agent")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for context continuity")
    include_job_insights: bool = Field(True, description="Include recent job matches in context")
    include_activity_history: bool = Field(True, description="Include recent activity in context")


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str = Field(..., description="AI agent's response")
    conversation_id: str = Field(..., description="Conversation ID for tracking")
    context_used: Dict[str, Any] = Field(..., description="Context information used by the agent")
    suggestions: List[str] = Field(default_factory=list, description="Follow-up suggestions")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    processing_time: float = Field(..., description="Response processing time in seconds")


class ChatHistory(BaseModel):
    """Chat conversation history."""
    conversation_id: str
    messages: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    message_count: int


class ChatCapabilities(BaseModel):
    """Available chat agent capabilities."""
    features: List[str]
    supported_topics: List[str]
    ai_models: List[str]
    limitations: List[str]


# API Endpoints
@router.post("/", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatMessage,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_session),
    current_user: User = Depends(get_current_active_user)
) -> ChatResponse:
    """
    Chat with the JobGenie AI agent for personalized career guidance.
    
    REFACTORED: Now calls Agent Microservice via REST API instead of direct AI integration.
    """
    start_time = datetime.utcnow()
    
    try:
        # Load user context for the agent
        context = await _load_user_context(
            user_id=current_user.id,
            db=db,
            include_job_insights=request.include_job_insights,
            include_activity_history=request.include_activity_history
        )
        
        # Generate conversation ID if not provided
        conversation_id = request.conversation_id or f"user_{current_user.id}_{int(start_time.timestamp())}"
        
        # Call Agent Microservice via REST API
        agent_client = await get_agent_client()
        
        agent_response = await retry_async(
            agent_client.chat,
            kwargs={
                "message": request.message,
                "conversation_id": conversation_id,
                "context": context
            },
            max_attempts=3,
            delay=1.0
        )
        
        # Calculate processing time
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Create response from agent microservice response
        chat_response = ChatResponse(
            response=agent_response.get("response", "I apologize, but I'm having trouble processing your request right now."),
            conversation_id=agent_response.get("conversation_id", conversation_id),
            context_used={
                "resume_included": bool(context.get("current_resume")),
                "preferences_included": bool(context.get("job_preferences")),
                "activity_included": bool(context.get("recent_activity")),
                "agent_service": "microservice"
            },
            suggestions=agent_response.get("suggestions", []),
            processing_time=processing_time
        )
        
        # Log activity in background
        background_tasks.add_task(
            _log_chat_activity,
            user_id=current_user.id,
            message=request.message,
            response=chat_response.response,
            conversation_id=chat_response.conversation_id,
            processing_time=processing_time,
            db=db
        )
        
        logger.info(f"Chat response from agent service for user {current_user.id} in {processing_time:.2f}s")
        return chat_response
        
    except AgentClientError as e:
        logger.error(f"Agent service error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI agent service is currently unavailable: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Chat error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your message"
        )


@router.get("/history/{conversation_id}", response_model=ChatHistory)
async def get_chat_history(
    conversation_id: str,
    current_user: User = Depends(get_current_active_user)
) -> ChatHistory:
    """
    Get chat conversation history from Agent Microservice.
    """
    try:
        # Call Agent Microservice for chat history
        agent_client = await get_agent_client()
        history_data = await agent_client.get_chat_history(conversation_id)
        
        return ChatHistory(
            conversation_id=conversation_id,
            messages=history_data,
            created_at=datetime.utcnow(),  # Placeholder - agent should provide this
            updated_at=datetime.utcnow(),  # Placeholder - agent should provide this
            message_count=len(history_data)
        )
        
    except AgentClientError as e:
        logger.error(f"Failed to get chat history for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat history service is currently unavailable"
        )
    except Exception as e:
        logger.error(f"Chat history error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while retrieving chat history"
        )


@router.delete("/history/{conversation_id}")
async def clear_chat_history(
    conversation_id: str,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Clear chat conversation history via Agent Microservice.
    """
    try:
        # Call Agent Microservice to clear history
        agent_client = await get_agent_client()
        success = await agent_client.clear_chat_history(conversation_id)
        
        return {
            "success": success,
            "conversation_id": conversation_id,
            "message": "Chat history cleared successfully" if success else "Conversation not found"
        }
        
    except AgentClientError as e:
        logger.error(f"Failed to clear chat history for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat service is currently unavailable"
        )
    except Exception as e:
        logger.error(f"Clear chat history error for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while clearing chat history"
        )


@router.get("/capabilities", response_model=ChatCapabilities)
async def get_chat_capabilities(
    current_user: User = Depends(get_current_active_user)
) -> ChatCapabilities:
    """
    Get available chat agent capabilities from Agent Microservice.
    """
    try:
        # Try to get capabilities from agent service
        agent_client = await get_agent_client()
        health_status = await agent_client.health_check()
        
        # Return capabilities based on agent service status
        return ChatCapabilities(
            features=[
                "Resume Analysis",
                "Career Guidance", 
                "Job Search Assistance",
                "Cover Letter Help",
                "Interview Preparation",
                "Skill Recommendations"
            ],
            supported_topics=[
                "Career Planning",
                "Job Applications",
                "Resume Optimization",
                "Skill Development",
                "Industry Insights",
                "Salary Negotiation"
            ],
            ai_models=["GPT-4", "CrewAI", "LangChain"],
            limitations=[
                "Responses are AI-generated and should be reviewed",
                "Cannot guarantee job placement success",
                "Limited to career and job-related topics",
                "Dependent on agent microservice availability"
            ]
        )
        
    except Exception as e:
        logger.warning(f"Could not get capabilities from agent service: {e}")
        # Return default capabilities if agent service is unavailable
        return ChatCapabilities(
            features=["Basic Chat (Limited Mode)"],
            supported_topics=["General Career Advice"],
            ai_models=["Fallback Mode"],
            limitations=["Agent service currently unavailable"]
        )


# ===================================================================
# Helper Functions
# ===================================================================

async def _load_user_context(
    user_id: int,
    db: Session,
    include_job_insights: bool = True,
    include_activity_history: bool = True
) -> Dict[str, Any]:
    """
    Load user context for AI agent processing.
    """
    context = {
        "user_id": user_id,
        "current_resume": None,
        "job_preferences": None,
        "recent_activity": None
    }
    
    try:
        # Load current resume
        resume_stmt = select(UserResume).where(
            UserResume.user_id == user_id,
            UserResume.is_active == True
        ).order_by(UserResume.updated_at.desc())
        
        resume = db.exec(resume_stmt).first()
        if resume:
            context["current_resume"] = {
                "content": resume.content,
                "skills": resume.skills,
                "experience_years": resume.experience_years,
                "education": resume.education
            }
        
        # Load user preferences (placeholder - implement based on your user model)
        context["job_preferences"] = {
            "preferred_roles": [],
            "preferred_locations": [],
            "salary_range": None,
            "remote_preference": None
        }
        
        # Load recent activity if requested
        if include_activity_history:
            activity_stmt = select(UserActivityLog).where(
                UserActivityLog.user_id == user_id
            ).order_by(UserActivityLog.created_at.desc()).limit(10)
            
            recent_activities = db.exec(activity_stmt).all()
            context["recent_activity"] = [
                {
                    "type": activity.activity_type,
                    "description": activity.description,
                    "timestamp": activity.created_at.isoformat()
                }
                for activity in recent_activities
            ]
        
        return context
        
    except Exception as e:
        logger.error(f"Failed to load user context for user {user_id}: {e}")
        return context


async def _log_chat_activity(
    user_id: int,
    message: str,
    response: str,
    conversation_id: str,
    processing_time: float,
    db: Session
) -> None:
    """
    Log chat activity to database.
    """
    try:
        await log_activity(
            user_id=user_id,
            activity_type=ActivityType.CHAT_INTERACTION,
            description=f"Chat: {message[:50]}...",
            metadata={
                "message_length": len(message),
                "response_length": len(response),
                "conversation_id": conversation_id,
                "processing_time": processing_time,
                "agent_service": "microservice"
            },
            db=db
        )
    except Exception as e:
        logger.error(f"Failed to log chat activity for user {user_id}: {e}") 