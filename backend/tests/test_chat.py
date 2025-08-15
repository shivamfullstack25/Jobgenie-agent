"""
Tests for the Chat Agent API.

This module contains comprehensive tests for the JobGenie chat agent functionality,
including API endpoints, chat agent service, conversation management, and streaming.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient
from sqlmodel import Session, create_engine, SQLModel
from sqlmodel.pool import StaticPool
import json
from datetime import datetime

from app.main import app
from app.core.database import get_session
from app.models.user import User
from app.models.user_resume import UserResume
from app.models.activity_log import UserActivityLog, ActivityType
from app.services.chat_agent import JobGenieChatAgent, ChatContext, ConversationManager
from app.api.v1.chat import _load_user_context


# Test database setup
@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="test_user")
def test_user_fixture(session: Session):
    """Create a test user with resume and preferences."""
    user = User(
        email="test@example.com",
        password_hash="hashed_password",
        first_name="John",
        last_name="Doe",
        bio="Software engineer with 5 years experience",
        job_preferences={
            "roles": ["Software Engineer", "Full Stack Developer"],
            "locations": ["San Francisco", "Remote"],
            "salary_range": "100k-150k",
            "job_type": "full-time"
        },
        is_active=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    
    # Add a test resume
    resume = UserResume(
        user_id=user.id,
        filename="test_resume.pdf",
        original_filename="john_doe_resume.pdf",
        file_path="/test/path/resume.pdf",
        extracted_text="John Doe\nSoftware Engineer\n\nExperience:\n- 5 years Python development\n- React and FastAPI expertise\n- Led team of 3 developers",
        metadata={
            "skills": ["Python", "React", "FastAPI", "PostgreSQL"],
            "experience_level": "Senior",
            "total_experience": "5 years"
        },
        tags=["technical", "leadership"],
        is_default=True
    )
    session.add(resume)
    session.commit()
    
    return user


@pytest.fixture(name="auth_headers")
def auth_headers_fixture():
    """Mock authentication headers."""
    return {"Authorization": "Bearer test_token"}


class TestChatAPI:
    """Test cases for Chat API endpoints."""
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_chat_basic_message(self, mock_get_user, client, test_user, auth_headers):
        """Test basic chat message functionality."""
        mock_get_user.return_value = test_user
        
        with patch('app.services.chat_agent.JobGenieChatAgent') as mock_agent_class:
            mock_agent = Mock()
            mock_agent.respond = AsyncMock(return_value={
                "response": "Hello! I'd be happy to help with your career questions.",
                "conversation_id": "test_conv_123",
                "context_summary": {"message_count": 1},
                "suggestions": ["Tell me about your experience", "What are your career goals?"]
            })
            mock_agent_class.return_value = mock_agent
            
            response = client.post(
                "/api/v1/chat/",
                json={
                    "message": "Hello, I need help with my career"
                },
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "response" in data
            assert "conversation_id" in data
            assert "suggestions" in data
            assert data["response"] == "Hello! I'd be happy to help with your career questions."
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_chat_with_context(self, mock_get_user, client, test_user, auth_headers):
        """Test chat with full user context."""
        mock_get_user.return_value = test_user
        
        with patch('app.services.chat_agent.JobGenieChatAgent') as mock_agent_class:
            mock_agent = Mock()
            mock_agent.respond = AsyncMock(return_value={
                "response": "Based on your 5 years of Python experience and React skills, I recommend focusing on senior full-stack positions.",
                "conversation_id": "test_conv_123",
                "context_summary": {
                    "message_count": 1,
                    "user_profile_available": True,
                    "resume_available": True
                },
                "suggestions": ["Show me job recommendations", "Help improve my resume"]
            })
            mock_agent_class.return_value = mock_agent
            
            response = client.post(
                "/api/v1/chat/",
                json={
                    "message": "What are my top strengths?",
                    "include_job_insights": True,
                    "include_activity_history": True
                },
                headers=auth_headers
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "Python" in data["response"] or "React" in data["response"]
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_chat_capabilities(self, mock_get_user, client, test_user, auth_headers):
        """Test chat capabilities endpoint."""
        mock_get_user.return_value = test_user
        
        response = client.get(
            "/api/v1/chat/capabilities",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "features" in data
        assert "supported_topics" in data
        assert "ai_models" in data
        assert "limitations" in data
        
        # Check specific capabilities
        assert "Resume analysis and feedback" in data["features"]
        assert "Job search strategy guidance" in data["features"]
        assert "Career development" in data["supported_topics"]
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_chat_history(self, mock_get_user, client, test_user, session, auth_headers):
        """Test chat history retrieval."""
        mock_get_user.return_value = test_user
        
        # Add some chat activity logs
        activity1 = UserActivityLog(
            user_id=test_user.id,
            activity_type=ActivityType.CHAT_MESSAGE,
            entity_type="chat",
            entity_id="conv_123",
            details={
                "conversation_id": "conv_123",
                "message": "Hello",
                "response": "Hi there!",
                "processing_time": 1.5
            }
        )
        activity2 = UserActivityLog(
            user_id=test_user.id,
            activity_type=ActivityType.CHAT_MESSAGE,
            entity_type="chat",
            entity_id="conv_123",
            details={
                "conversation_id": "conv_123",
                "message": "What are my strengths?",
                "response": "Your top strengths include Python and React expertise.",
                "processing_time": 2.1
            }
        )
        session.add(activity1)
        session.add(activity2)
        session.commit()
        
        response = client.get(
            "/api/v1/chat/history",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert data[0]["conversation_id"] == "conv_123"
        assert data[0]["message_count"] == 2
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_delete_conversation(self, mock_get_user, client, test_user, session, auth_headers):
        """Test conversation deletion."""
        mock_get_user.return_value = test_user
        
        # Add chat activity
        activity = UserActivityLog(
            user_id=test_user.id,
            activity_type=ActivityType.CHAT_MESSAGE,
            entity_type="chat",
            entity_id="conv_to_delete",
            details={
                "conversation_id": "conv_to_delete",
                "message": "Test message",
                "response": "Test response"
            }
        )
        session.add(activity)
        session.commit()
        
        response = client.delete(
            "/api/v1/chat/history/conv_to_delete",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "deleted successfully" in data["message"]
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_chat_streaming(self, mock_get_user, client, test_user, auth_headers):
        """Test streaming chat response."""
        mock_get_user.return_value = test_user
        
        with patch('app.services.chat_agent.JobGenieChatAgent') as mock_agent_class:
            async def mock_stream():
                yield '{"token": "Hello", "type": "token"}'
                yield '{"token": " there!", "type": "token"}'
                yield '{"type": "complete", "conversation_id": "test_123"}'
            
            mock_agent = Mock()
            mock_agent.stream_response = mock_stream
            mock_agent_class.return_value = mock_agent
            
            response = client.post(
                "/api/v1/chat/stream",
                json={"message": "Hello"},
                headers=auth_headers
            )
            
            assert response.status_code == 200
            assert response.headers["content-type"] == "text/plain; charset=utf-8"
    
    def test_chat_message_validation(self, client, auth_headers):
        """Test chat message validation."""
        with patch('app.core.dependencies.get_current_active_user'):
            # Test empty message
            response = client.post(
                "/api/v1/chat/",
                json={"message": ""},
                headers=auth_headers
            )
            assert response.status_code == 422
            
            # Test message too long
            long_message = "x" * 2001
            response = client.post(
                "/api/v1/chat/",
                json={"message": long_message},
                headers=auth_headers
            )
            assert response.status_code == 422


class TestChatAgent:
    """Test cases for the ChatAgent service."""
    
    def test_conversation_manager(self):
        """Test conversation manager functionality."""
        manager = ConversationManager()
        
        # Test initial state
        assert manager.message_count == 0
        assert len(manager.get_history()) == 0
        
        # Add messages
        manager.add_message("Hello", "Hi there!")
        manager.add_message("How are you?", "I'm doing well, thanks!")
        
        assert manager.message_count == 2
        assert len(manager.get_history()) == 4  # 2 user + 2 AI messages
        
        # Test context summary
        summary = manager.get_context_summary()
        assert summary["message_count"] == 2
        assert summary["conversation_id"] == manager.conversation_id
    
    @pytest.mark.asyncio
    async def test_chat_context_creation(self):
        """Test chat context creation."""
        context = ChatContext(
            user_profile={
                "id": "user_123",
                "name": "John Doe",
                "email": "john@example.com"
            },
            resume={
                "filename": "resume.pdf",
                "extracted_text": "John Doe, Software Engineer...",
                "metadata": {"skills": ["Python", "React"]}
            },
            preferences={"role": "Software Engineer"}
        )
        
        assert context.user_profile["name"] == "John Doe"
        assert context.resume["filename"] == "resume.pdf"
        assert context.preferences["role"] == "Software Engineer"
        assert context.recent_activity == []  # Default empty list
    
    @pytest.mark.asyncio
    async def test_chat_agent_initialization(self):
        """Test chat agent initialization."""
        context = ChatContext(
            user_profile={
                "id": "user_123",
                "name": "John Doe",
                "email": "john@example.com"
            }
        )
        
        with patch('app.services.chat_agent.ChatOpenAI') as mock_openai:
            mock_llm = Mock()
            mock_openai.return_value = mock_llm
            
            agent = JobGenieChatAgent(
                user_id="user_123",
                context=context
            )
            
            assert agent.user_id == "user_123"
            assert agent.context.user_profile["name"] == "John Doe"
            assert agent.conversation_manager is not None
    
    @pytest.mark.asyncio
    async def test_chat_agent_response(self):
        """Test chat agent response generation."""
        context = ChatContext(
            user_profile={
                "id": "user_123",
                "name": "John Doe",
                "email": "john@example.com",
                "bio": "Software engineer"
            },
            resume={
                "extracted_text": "Experienced Python developer with React skills",
                "metadata": {"skills": ["Python", "React", "FastAPI"]}
            }
        )
        
        with patch('app.services.chat_agent.ChatOpenAI') as mock_openai:
            mock_response = Mock()
            mock_response.content = "Based on your Python and React experience, I recommend focusing on full-stack positions."
            
            mock_llm = Mock()
            mock_llm.ainvoke = AsyncMock(return_value=mock_response)
            mock_openai.return_value = mock_llm
            
            agent = JobGenieChatAgent(
                user_id="user_123",
                context=context
            )
            
            response = await agent.respond("What are my strengths?")
            
            assert "response" in response
            assert "conversation_id" in response
            assert "suggestions" in response
            assert "Python" in response["response"] or "React" in response["response"]
    
    @pytest.mark.asyncio
    async def test_load_user_context(self, session, test_user):
        """Test loading user context from database."""
        context = await _load_user_context(
            user_id=test_user.id,
            db=session,
            include_job_insights=True,
            include_activity_history=True
        )
        
        assert context.user_profile["id"] == test_user.id
        assert context.user_profile["name"] == "John Doe"
        assert context.resume is not None
        assert context.resume["filename"] == "test_resume.pdf"
        assert "Python" in context.resume["metadata"]["skills"]


class TestChatErrorHandling:
    """Test error handling in chat functionality."""
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_chat_agent_error(self, mock_get_user, client, test_user, auth_headers):
        """Test chat agent error handling."""
        mock_get_user.return_value = test_user
        
        with patch('app.services.chat_agent.JobGenieChatAgent') as mock_agent_class:
            mock_agent = Mock()
            mock_agent.respond = AsyncMock(side_effect=Exception("AI service unavailable"))
            mock_agent_class.return_value = mock_agent
            
            response = client.post(
                "/api/v1/chat/",
                json={"message": "Hello"},
                headers=auth_headers
            )
            
            assert response.status_code == 500
            data = response.json()
            assert "Failed to process chat message" in data["detail"]
    
    @patch('app.core.dependencies.get_current_active_user')
    def test_user_not_found_error(self, mock_get_user, client, auth_headers):
        """Test user not found error handling."""
        mock_get_user.return_value = None
        
        response = client.post(
            "/api/v1/chat/",
            json={"message": "Hello"},
            headers=auth_headers
        )
        
        assert response.status_code == 401  # Unauthorized
    
    def test_invalid_conversation_deletion(self, client, test_user, auth_headers):
        """Test deleting non-existent conversation."""
        with patch('app.core.dependencies.get_current_active_user') as mock_get_user:
            mock_get_user.return_value = test_user
            
            response = client.delete(
                "/api/v1/chat/history/non_existent_conv",
                headers=auth_headers
            )
            
            assert response.status_code == 404


class TestChatIntegration:
    """Integration tests for chat functionality."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_chat_flow(self, session, test_user):
        """Test complete chat flow from message to response."""
        # This would be a more comprehensive integration test
        # that tests the entire flow with real database interactions
        
        context = await _load_user_context(
            user_id=test_user.id,
            db=session
        )
        
        # Verify context was loaded correctly
        assert context.user_profile["id"] == test_user.id
        assert context.resume is not None
        
        # Test that we can create a chat agent with this context
        with patch('app.services.chat_agent.ChatOpenAI'):
            agent = JobGenieChatAgent(
                user_id=test_user.id,
                context=context
            )
            assert agent is not None


if __name__ == "__main__":
    pytest.main([__file__]) 