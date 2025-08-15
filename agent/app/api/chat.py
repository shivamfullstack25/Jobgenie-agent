"""
Chat API endpoints for conversational AI
"""

from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from loguru import logger

from app.services.langchain_service import LangChainService


router = APIRouter()


class ChatRequest(BaseModel):
    """Request model for chat"""
    message: str = Field(..., description="User message")
    conversation_id: Optional[str] = Field(default="default", description="Conversation ID")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")


class ChatResponse(BaseModel):
    """Response model for chat"""
    success: bool
    response: str
    conversation_id: str
    suggestions: Optional[list] = None
    error: Optional[str] = None


def get_langchain_service(request: Request) -> LangChainService:
    """Dependency to get LangChain service"""
    return request.app.state.langchain_service


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    langchain_service: LangChainService = Depends(get_langchain_service)
):
    """
    Process chat message and return AI response
    """
    try:
        if not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Process chat message
        result = await langchain_service.chat(
            message=request.message,
            conversation_id=request.conversation_id,
            context=request.context
        )
        
        if not result["success"]:
            raise HTTPException(status_code=500, detail=result.get("error", "Chat processing failed"))
        
        # Generate suggestions for next questions
        suggestions = await langchain_service.generate_suggestions(request.conversation_id)
        
        logger.info(f"Processed chat message for conversation: {request.conversation_id}")
        
        return ChatResponse(
            success=True,
            response=result["response"],
            conversation_id=result["conversation_id"],
            suggestions=suggestions
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")


@router.get("/chat/history/{conversation_id}")
async def get_chat_history(
    conversation_id: str,
    langchain_service: LangChainService = Depends(get_langchain_service)
):
    """
    Get chat history for a conversation
    """
    try:
        history = await langchain_service.get_conversation_history(conversation_id)
        return {
            "success": True,
            "conversation_id": conversation_id,
            "history": history
        }
    
    except Exception as e:
        logger.error(f"Failed to get chat history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get chat history: {str(e)}")


@router.delete("/chat/history/{conversation_id}")
async def clear_chat_history(
    conversation_id: str,
    langchain_service: LangChainService = Depends(get_langchain_service)
):
    """
    Clear chat history for a conversation
    """
    try:
        success = await langchain_service.clear_conversation(conversation_id)
        return {
            "success": success,
            "conversation_id": conversation_id,
            "message": "Chat history cleared" if success else "Conversation not found"
        }
    
    except Exception as e:
        logger.error(f"Failed to clear chat history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear chat history: {str(e)}") 