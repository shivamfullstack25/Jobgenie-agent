"""
Pydantic schemas for Chat API endpoints.

This module defines the request and response models for the JobGenie chat agent API,
including message validation, conversation tracking, and response formatting.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum


class ChatMessageType(str, Enum):
    """Types of chat messages."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatPriority(str, Enum):
    """Chat request priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class ChatMessageRequest(BaseModel):
    """Request model for sending a chat message."""
    message: str = Field(
        ..., 
        min_length=1, 
        max_length=2000, 
        description="User's message to the AI agent"
    )
    conversation_id: Optional[str] = Field(
        None, 
        description="Conversation ID for context continuity"
    )
    include_job_insights: bool = Field(
        True, 
        description="Include recent job matches in context"
    )
    include_activity_history: bool = Field(
        True, 
        description="Include recent activity in context"
    )
    priority: ChatPriority = Field(
        ChatPriority.NORMAL,
        description="Priority level for message processing"
    )
    context_preferences: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional context preferences for this message"
    )
    
    @validator('message')
    def validate_message(cls, v):
        if not v.strip():
            raise ValueError('Message cannot be empty or whitespace only')
        return v.strip()


class ChatMessageResponse(BaseModel):
    """Response model for chat messages."""
    response: str = Field(..., description="AI agent's response")
    conversation_id: str = Field(..., description="Conversation ID for tracking")
    context_used: Dict[str, Any] = Field(..., description="Context information used by the agent")
    suggestions: List[str] = Field(default_factory=list, description="Follow-up suggestions")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    processing_time: float = Field(..., description="Response processing time in seconds")
    confidence_score: Optional[float] = Field(None, description="AI confidence in response")
    message_id: Optional[str] = Field(None, description="Unique message identifier")


class ChatHistoryMessage(BaseModel):
    """Individual message in chat history."""
    message_id: str
    content: str
    message_type: ChatMessageType
    timestamp: datetime
    processing_time: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatConversation(BaseModel):
    """Complete conversation history."""
    conversation_id: str
    messages: List[ChatHistoryMessage]
    created_at: datetime
    updated_at: datetime
    message_count: int
    total_tokens: Optional[int] = None
    topics: List[str] = Field(default_factory=list)
    summary: Optional[str] = None


class ChatCapabilities(BaseModel):
    """Available chat agent capabilities."""
    features: List[str]
    supported_topics: List[str]
    ai_models: List[str]
    limitations: List[str]
    max_message_length: int = 2000
    max_conversation_length: int = 50
    supported_languages: List[str] = Field(default_factory=lambda: ["English"])


class ChatStats(BaseModel):
    """Chat usage statistics."""
    total_conversations: int
    total_messages: int
    average_response_time: float
    most_common_topics: List[str]
    satisfaction_rating: Optional[float] = None
    last_chat_at: Optional[datetime] = None


class ChatStreamToken(BaseModel):
    """Individual token in streaming response."""
    token: str
    token_type: str = "content"
    conversation_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatStreamComplete(BaseModel):
    """Stream completion signal."""
    type: str = "complete"
    conversation_id: str
    message_count: int
    processing_time: float
    full_response: str


class ChatStreamError(BaseModel):
    """Stream error signal."""
    type: str = "error"
    error_code: str
    error_message: str
    conversation_id: Optional[str] = None


class ChatFeedback(BaseModel):
    """User feedback on chat responses."""
    conversation_id: str
    message_id: str
    rating: int = Field(..., ge=1, le=5, description="Rating from 1-5 stars")
    feedback_text: Optional[str] = Field(None, max_length=500)
    helpful: bool = Field(..., description="Whether the response was helpful")
    categories: List[str] = Field(default_factory=list, description="Feedback categories")
    
    @validator('rating')
    def validate_rating(cls, v):
        if v < 1 or v > 5:
            raise ValueError('Rating must be between 1 and 5')
        return v


class ChatAnalytics(BaseModel):
    """Chat analytics and insights."""
    time_period: str
    total_conversations: int
    total_messages: int
    unique_users: int
    average_conversation_length: float
    average_response_time: float
    top_topics: List[Dict[str, Any]]
    user_satisfaction: float
    response_accuracy: Optional[float] = None
    
    
class ChatContextSummary(BaseModel):
    """Summary of context used in chat response."""
    conversation_id: str
    message_count: int
    user_profile_available: bool
    resume_available: bool
    recent_activity_count: int
    job_insights_count: int
    preferences_available: bool
    model_used: str
    conversation_duration: float


class ChatModelInfo(BaseModel):
    """Information about available chat models."""
    model_id: str
    name: str
    description: str
    capabilities: List[str]
    cost_tier: str
    speed_tier: str
    context_window: int
    max_tokens: int
    supports_streaming: bool


class ChatConfigurationRequest(BaseModel):
    """Request to configure chat preferences."""
    default_model: Optional[str] = None
    include_job_insights: bool = True
    include_activity_history: bool = True
    response_style: str = Field("professional", description="Response style preference")
    max_suggestions: int = Field(3, ge=1, le=10)
    conversation_memory: int = Field(20, ge=5, le=50)
    
    @validator('response_style')
    def validate_response_style(cls, v):
        allowed_styles = ["professional", "casual", "detailed", "concise"]
        if v not in allowed_styles:
            raise ValueError(f'Response style must be one of: {allowed_styles}')
        return v


class ChatConfigurationResponse(BaseModel):
    """Response with current chat configuration."""
    user_id: str
    configuration: ChatConfigurationRequest
    updated_at: datetime
    effective_immediately: bool = True


# Error response models
class ChatError(BaseModel):
    """Chat API error response."""
    error_code: str
    error_message: str
    details: Optional[Dict[str, Any]] = None
    conversation_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatValidationError(BaseModel):
    """Chat input validation error."""
    field: str
    message: str
    invalid_value: Any
    allowed_values: Optional[List[Any]] = None


# Export models for API documentation
__all__ = [
    "ChatMessageRequest",
    "ChatMessageResponse", 
    "ChatHistoryMessage",
    "ChatConversation",
    "ChatCapabilities",
    "ChatStats",
    "ChatStreamToken",
    "ChatStreamComplete",
    "ChatStreamError",
    "ChatFeedback",
    "ChatAnalytics",
    "ChatContextSummary",
    "ChatModelInfo",
    "ChatConfigurationRequest",
    "ChatConfigurationResponse",
    "ChatError",
    "ChatValidationError"
] 