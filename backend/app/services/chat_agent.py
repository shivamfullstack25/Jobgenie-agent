"""
JobGenie Chat Agent Service
Provides intelligent conversation and job search assistance using LLM
"""

import asyncio
import json
from typing import Dict, Any, List, Optional, AsyncGenerator
from enum import Enum
import logging
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_community.llms import Ollama
from langchain.memory import ConversationBufferWindowMemory
from langchain.schema import BaseMessage

from app.core.config import settings
from app.core.redis import redis_manager

logger = logging.getLogger(__name__)


class ChatModelType(Enum):
    """Supported chat model types."""
    OPENAI_GPT4 = "openai_gpt4"
    OPENAI_GPT35_TURBO = "openai_gpt35_turbo"
    OLLAMA_LOCAL = "ollama_local"


class ConversationContext:
    """Maintains conversation context and history."""
    
    def __init__(self, user_id: str, session_id: str):
        self.user_id = user_id
        self.session_id = session_id
        self.history: List[Dict[str, Any]] = []
        self.context: Dict[str, Any] = {}
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """Add a message to conversation history."""
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        self.history.append(message)
        self.updated_at = datetime.utcnow()

    def get_recent_messages(self, limit: int = 10) -> List[BaseMessage]:
        """Get recent messages formatted for LangChain."""
        messages = []
        recent_history = self.history[-limit:] if len(self.history) > limit else self.history
        
        for msg in recent_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        
        return messages

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "history": self.history,
            "context": self.context,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }


class JobGenieChatAgent:
    """
    Intelligent chat agent for JobGenie platform.
    Provides career advice, job search assistance, and resume insights.
    """
    
    def __init__(
        self,
        model_type: ChatModelType = ChatModelType.OPENAI_GPT35_TURBO,
        temperature: float = 0.7,
        max_tokens: int = 2048
    ):
        self.model_type = model_type
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # Initialize LLM
        self.llm = self._initialize_llm()
        
        # Create system prompt
        self.system_prompt = self._create_system_prompt()
        
        # Initialize conversation storage
        self.conversations: Dict[str, ConversationContext] = {}
        
        logger.info(f"JobGenie Chat Agent initialized with model: {model_type.value}")

    def _create_system_prompt(self) -> str:
        """Create system prompt for the chat agent."""
        return """You are JobGenie AI, an expert career coach and job search assistant. 

Your capabilities include:
- Career guidance and job search strategy
- Resume analysis and improvement suggestions  
- Interview preparation and tips
- Industry insights and salary information
- Job market trends and opportunities
- Skill development recommendations
- Company research and culture insights

Guidelines:
- Be helpful, professional, and encouraging
- Provide specific, actionable advice
- Ask clarifying questions when needed
- Stay focused on career and job search topics
- Use JobGenie's features when relevant
- Be honest about limitations

Remember: You're helping users advance their careers and find their ideal jobs."""

    def _initialize_llm(self):
        """Initialize the appropriate LLM based on model type."""
        try:
            if self.model_type == ChatModelType.OPENAI_GPT4:
                return ChatOpenAI(
                    model="gpt-4",
                    temperature=self.temperature,
                    openai_api_key=settings.openai_api_key,
                    streaming=True,
                    max_tokens=self.max_tokens
                )
            elif self.model_type == ChatModelType.OPENAI_GPT35_TURBO:
                return ChatOpenAI(
                    model="gpt-3.5-turbo",
                    temperature=self.temperature,
                    openai_api_key=settings.openai_api_key,
                    streaming=True,
                    max_tokens=self.max_tokens
                )
            elif self.model_type == ChatModelType.OLLAMA_LOCAL:
                return Ollama(
                    model="llama2",
                    temperature=self.temperature
                )
            else:
                # Default to GPT-3.5-turbo
                return ChatOpenAI(
                    model="gpt-3.5-turbo",
                    temperature=self.temperature,
                    openai_api_key=settings.openai_api_key,
                    streaming=True,
                    max_tokens=self.max_tokens
                )
        except Exception as e:
            logger.error(f"Failed to initialize LLM {self.model_type}: {str(e)}")
            # Fallback to a basic model
            return ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0.7,
                openai_api_key=settings.openai_api_key,
                max_tokens=2048
            )

    async def get_conversation(self, user_id: str, session_id: str) -> ConversationContext:
        """Get or create conversation context."""
        key = f"{user_id}:{session_id}"
        
        if key not in self.conversations:
            # Try to load from Redis cache
            try:
                redis_client = redis_manager.get_redis_client()
                cached_data = redis_client.get(f"chat_session:{key}")
                
                if cached_data:
                    data = json.loads(cached_data)
                    conversation = ConversationContext(user_id, session_id)
                    conversation.history = data.get("history", [])
                    conversation.context = data.get("context", {})
                    self.conversations[key] = conversation
                else:
                    # Create new conversation
                    self.conversations[key] = ConversationContext(user_id, session_id)
                    
            except Exception as e:
                logger.warning(f"Failed to load conversation from cache: {e}")
                self.conversations[key] = ConversationContext(user_id, session_id)
        
        return self.conversations[key]

    async def save_conversation(self, conversation: ConversationContext):
        """Save conversation to Redis cache."""
        try:
            redis_client = redis_manager.get_redis_client()
            key = f"chat_session:{conversation.user_id}:{conversation.session_id}"
            
            # Save with 24 hour expiration
            redis_client.setex(
                key,
                86400,  # 24 hours
                json.dumps(conversation.to_dict())
            )
            
        except Exception as e:
            logger.warning(f"Failed to save conversation to cache: {e}")

    async def chat(
        self,
        user_id: str,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Process a chat message and return AI response.
        
        Args:
            user_id: User identifier
            session_id: Chat session identifier  
            message: User message
            context: Additional context (resume data, job preferences, etc.)
            
        Returns:
            AI assistant response
        """
        try:
            # Get conversation context
            conversation = await self.get_conversation(user_id, session_id)
            
            # Update context if provided
            if context:
                conversation.context.update(context)
            
            # Add user message to history
            conversation.add_message("user", message)
            
            # Prepare messages for LLM
            messages = [
                SystemMessage(content=self.system_prompt)
            ]
            
            # Add conversation history
            messages.extend(conversation.get_recent_messages())
            
            # Add current context if available
            if conversation.context:
                context_msg = f"User context: {json.dumps(conversation.context, indent=2)}"
                messages.append(SystemMessage(content=context_msg))
            
            # Generate response
            response = await self.llm.ainvoke(messages)
            
            # Extract response content
            response_content = response.content if hasattr(response, 'content') else str(response)
            
            # Add assistant response to history
            conversation.add_message("assistant", response_content)
            
            # Save conversation
            await self.save_conversation(conversation)
            
            return response_content
            
        except Exception as e:
            logger.error(f"Error in chat processing: {str(e)}")
            return "I apologize, but I'm experiencing technical difficulties. Please try again in a moment."

    async def stream_chat(
        self,
        user_id: str,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat response for real-time updates.
        
        Args:
            user_id: User identifier
            session_id: Chat session identifier
            message: User message
            context: Additional context
            
        Yields:
            Streaming response chunks
        """
        try:
            # Get conversation context
            conversation = await self.get_conversation(user_id, session_id)
            
            # Update context if provided
            if context:
                conversation.context.update(context)
            
            # Add user message to history
            conversation.add_message("user", message)
            
            # Prepare messages for LLM
            messages = [
                SystemMessage(content=self.system_prompt)
            ]
            messages.extend(conversation.get_recent_messages())
            
            if conversation.context:
                context_msg = f"User context: {json.dumps(conversation.context, indent=2)}"
                messages.append(SystemMessage(content=context_msg))
            
            # Stream response
            full_response = ""
            async for chunk in self.llm.astream(messages):
                chunk_content = chunk.content if hasattr(chunk, 'content') else str(chunk)
                full_response += chunk_content
                yield chunk_content
            
            # Add complete response to history
            conversation.add_message("assistant", full_response)
            
            # Save conversation
            await self.save_conversation(conversation)
            
        except Exception as e:
            logger.error(f"Error in streaming chat: {str(e)}")
            yield "I apologize, but I'm experiencing technical difficulties. Please try again in a moment."

    async def get_conversation_history(
        self,
        user_id: str,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        try:
            conversation = await self.get_conversation(user_id, session_id)
            history = conversation.history
            
            if limit:
                history = history[-limit:]
            
            return history
            
        except Exception as e:
            logger.error(f"Error retrieving conversation history: {str(e)}")
            return []

    async def clear_conversation(self, user_id: str, session_id: str) -> bool:
        """Clear conversation history for a session."""
        try:
            key = f"{user_id}:{session_id}"
            
            # Remove from memory
            if key in self.conversations:
                del self.conversations[key]
            
            # Remove from Redis
            redis_client = redis_manager.get_redis_client()
            redis_client.delete(f"chat_session:{key}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error clearing conversation: {str(e)}")
            return False


# Global chat agent instance
_chat_agent: Optional[JobGenieChatAgent] = None


def get_chat_agent() -> JobGenieChatAgent:
    """Get or create global chat agent instance."""
    global _chat_agent
    
    if _chat_agent is None:
        model_type = ChatModelType.OPENAI_GPT4 if settings.openai_model == "gpt-4" else ChatModelType.OPENAI_GPT35_TURBO
        _chat_agent = JobGenieChatAgent(
            model_type=model_type,
            temperature=settings.openai_temperature,
            max_tokens=settings.openai_max_tokens
        )
    
    return _chat_agent 