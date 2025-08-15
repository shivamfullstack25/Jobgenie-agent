"""
LangChain Service for conversational AI and chat functionality
"""

from typing import Dict, List, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferWindowMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage
from langchain.callbacks.manager import CallbackManager
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler
from loguru import logger

from ..core.config import get_settings


class LangChainService:
    """Service for LangChain-based conversational AI"""
    
    def __init__(self):
        self.settings = get_settings()
        self.llm = self._initialize_llm()
        self.conversations: Dict[str, ConversationBufferWindowMemory] = {}
    
    def _initialize_llm(self) -> ChatOpenAI:
        """Initialize the language model"""
        callback_manager = CallbackManager([StreamingStdOutCallbackHandler()]) if self.settings.debug else None
        
        return ChatOpenAI(
            openai_api_key=self.settings.openai_api_key,
            model=self.settings.openai_model,
            temperature=0.7,
            callback_manager=callback_manager,
            verbose=self.settings.langchain_verbose
        )
    
    def _get_or_create_memory(self, conversation_id: str) -> ConversationBufferWindowMemory:
        """Get or create conversation memory for a user"""
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = ConversationBufferWindowMemory(
                k=10,  # Keep last 10 exchanges
                return_messages=True
            )
        return self.conversations[conversation_id]
    
    async def chat(self, message: str, conversation_id: str = "default", 
                  context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process chat message and return response"""
        try:
            memory = self._get_or_create_memory(conversation_id)
            
            # Build context-aware prompt
            system_context = self._build_system_context(context)
            
            # Prepare messages
            messages = []
            
            # Add system context if provided
            if system_context:
                messages.append(HumanMessage(content=f"Context: {system_context}"))
            
            # Add conversation history
            chat_history = memory.chat_memory.messages
            messages.extend(chat_history)
            
            # Add current message
            messages.append(HumanMessage(content=message))
            
            # Get response from LLM
            response = await self.llm.agenerate([messages])
            ai_response = response.generations[0][0].text
            
            # Update memory
            memory.chat_memory.add_user_message(message)
            memory.chat_memory.add_ai_message(ai_response)
            
            return {
                "success": True,
                "response": ai_response,
                "conversation_id": conversation_id,
                "message_count": len(memory.chat_memory.messages)
            }
            
        except Exception as e:
            logger.error(f"Chat processing failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "response": "I apologize, but I encountered an error processing your message. Please try again."
            }
    
    async def get_conversation_history(self, conversation_id: str) -> List[Dict[str, str]]:
        """Get conversation history for a user"""
        try:
            if conversation_id not in self.conversations:
                return []
            
            memory = self.conversations[conversation_id]
            messages = memory.chat_memory.messages
            
            history = []
            for message in messages:
                if isinstance(message, HumanMessage):
                    history.append({
                        "type": "human",
                        "content": message.content,
                        "timestamp": getattr(message, 'timestamp', None)
                    })
                elif isinstance(message, AIMessage):
                    history.append({
                        "type": "ai", 
                        "content": message.content,
                        "timestamp": getattr(message, 'timestamp', None)
                    })
            
            return history
            
        except Exception as e:
            logger.error(f"Failed to get conversation history: {e}")
            return []
    
    async def clear_conversation(self, conversation_id: str) -> bool:
        """Clear conversation history for a user"""
        try:
            if conversation_id in self.conversations:
                self.conversations[conversation_id].clear()
                return True
            return False
            
        except Exception as e:
            logger.error(f"Failed to clear conversation: {e}")
            return False
    
    def _build_system_context(self, context: Dict[str, Any] = None) -> str:
        """Build system context for the conversation"""
        base_context = """
        You are JobGenie AI, a helpful career assistant specializing in:
        - Resume analysis and optimization
        - Job search strategies
        - Cover letter writing
        - Interview preparation
        - Career coaching and guidance
        
        You provide personalized, actionable advice to help users advance their careers.
        Be professional, encouraging, and specific in your responses.
        """
        
        if not context:
            return base_context
        
        additional_context = []
        
        if context.get('user_profile'):
            profile = context['user_profile']
            additional_context.append(f"User Profile: {profile}")
        
        if context.get('current_resume'):
            additional_context.append("User has uploaded a resume for analysis")
        
        if context.get('job_preferences'):
            prefs = context['job_preferences']
            additional_context.append(f"Job Preferences: {prefs}")
        
        if context.get('recent_activity'):
            activity = context['recent_activity']
            additional_context.append(f"Recent Activity: {activity}")
        
        if additional_context:
            return base_context + "\n\nAdditional Context:\n" + "\n".join(additional_context)
        
        return base_context
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of user message"""
        try:
            prompt = f"""
            Analyze the sentiment and intent of this message:
            "{text}"
            
            Provide:
            1. Sentiment (positive/negative/neutral)
            2. Confidence score (0-1)
            3. Key emotions detected
            4. Intent classification (question/request/complaint/praise)
            
            Respond in JSON format.
            """
            
            response = await self.llm.agenerate([[HumanMessage(content=prompt)]])
            result = response.generations[0][0].text
            
            return {
                "success": True,
                "analysis": result
            }
            
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_suggestions(self, conversation_id: str) -> List[str]:
        """Generate conversation suggestions based on history"""
        try:
            memory = self._get_or_create_memory(conversation_id)
            history = memory.chat_memory.messages
            
            if not history:
                return [
                    "What are my resume's strengths?",
                    "How can I improve my job search?",
                    "Help me write a cover letter",
                    "What skills should I develop?"
                ]
            
            # Generate contextual suggestions based on conversation
            recent_messages = [msg.content for msg in history[-4:]]
            context = " ".join(recent_messages)
            
            prompt = f"""
            Based on this conversation context: {context}
            
            Generate 4 helpful follow-up questions the user might want to ask.
            Keep them concise and relevant to career development.
            """
            
            response = await self.llm.agenerate([[HumanMessage(content=prompt)]])
            suggestions_text = response.generations[0][0].text
            
            # Parse suggestions (simple implementation)
            suggestions = [s.strip() for s in suggestions_text.split('\n') if s.strip()]
            return suggestions[:4]
            
        except Exception as e:
            logger.error(f"Failed to generate suggestions: {e}")
            return [
                "What are my next steps?",
                "How can I improve?",
                "Tell me more about this topic",
                "What should I focus on?"
            ] 