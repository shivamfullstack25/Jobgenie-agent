#!/usr/bin/env python3
"""
JobGenie Agent Integration Testing Script
Tests the integration between Backend and Agent services.
"""

import os
import sys
import asyncio
import json
import time
from typing import Dict, List, Optional
import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add the backend directory to the path so we can import modules
backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

class AgentIntegrationTester:
    """Test client for Backend-Agent integration."""
    
    def __init__(
        self, 
        backend_url: str = None, 
        agent_url: str = None,
        auth_token: str = None
    ):
        self.backend_url = backend_url or os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
        self.agent_url = agent_url or os.getenv("AGENT_BASE_URL", "http://localhost:9000")
        self.headers = {
            "Content-Type": "application/json"
        }
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"


async def test_agent_integration():
    """Test backend integration with agent microservice"""
    
    print("🧪 Testing JobGenie Backend -> Agent Integration")
    print("=" * 60)
    
    try:
        # Test 1: Import agent client
        print("1️⃣ Testing agent client import...")
        from app.services.agent_client import get_agent_client, AgentClientError
        print("   ✅ Agent client imported successfully")
        
        # Test 2: Initialize agent client
        print("2️⃣ Testing agent client initialization...")
        agent_client = await get_agent_client()
        print("   ✅ Agent client initialized")
        
        # Test 3: Health check
        print("3️⃣ Testing agent service health check...")
        try:
            health_result = await agent_client.health_check()
            print(f"   Agent Status: {health_result.get('status', 'unknown')}")
            print(f"   Service: {health_result.get('service', 'unknown')}")
            if health_result.get('status') == 'healthy':
                print("   ✅ Agent service is healthy")
            else:
                print("   ⚠️  Agent service may have issues")
        except Exception as e:
            print(f"   ❌ Agent health check failed: {e}")
            print("   Make sure agent service is running on port 9000")
        
        # Test 4: Chat functionality
        print("4️⃣ Testing chat functionality...")
        try:
            chat_result = await agent_client.chat(
                message="What are the key skills for a software engineer?",
                conversation_id="test_integration"
            )
            
            if chat_result.get('success'):
                response = chat_result.get('response', '')
                print(f"   Chat Response: {response[:100]}...")
                print("   ✅ Chat integration successful")
            else:
                print(f"   ❌ Chat failed: {chat_result}")
                
        except AgentClientError as e:
            print(f"   ❌ Agent service error: {e}")
        except Exception as e:
            print(f"   ❌ Chat test failed: {e}")
        
        # Test 5: Resume analysis
        print("5️⃣ Testing resume analysis...")
        try:
            sample_resume = """
            John Doe
            Software Engineer
            
            Experience:
            - 5 years Python development
            - React and Node.js experience
            - AWS cloud deployment
            
            Skills: Python, JavaScript, React, Node.js, AWS, Docker
            """
            
            analysis_result = await agent_client.analyze_resume(
                resume_text=sample_resume,
                job_description="Senior Software Engineer position"
            )
            
            if analysis_result.get('success'):
                score = analysis_result.get('score', 'N/A')
                print(f"   Resume Score: {score}")
                print("   ✅ Resume analysis integration successful")
            else:
                print(f"   ❌ Resume analysis failed: {analysis_result}")
                
        except AgentClientError as e:
            print(f"   ❌ Agent service error: {e}")
        except Exception as e:
            print(f"   ❌ Resume analysis test failed: {e}")
        
        # Test 6: Generate insights
        print("6️⃣ Testing insights generation...")
        try:
            user_profile = {
                "experience_level": "senior",
                "preferred_roles": ["software engineer", "full stack developer"],
                "skills": ["python", "javascript", "react"]
            }
            
            insights_result = await agent_client.generate_insights(
                user_profile=user_profile,
                resume_text=sample_resume
            )
            
            if insights_result.get('success'):
                insights = insights_result.get('insights', '')
                print(f"   Insights: {insights[:100]}...")
                print("   ✅ Insights generation integration successful")
            else:
                print(f"   ❌ Insights generation failed: {insights_result}")
                
        except AgentClientError as e:
            print(f"   ❌ Agent service error: {e}")
        except Exception as e:
            print(f"   ❌ Insights test failed: {e}")
        
        # Cleanup
        await agent_client.close()
        print("\n🎉 Backend -> Agent integration tests completed!")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   Make sure you're running from the backend directory")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()


async def test_environment_setup():
    """Test environment configuration"""
    
    print("\n🔧 Testing Environment Configuration")
    print("=" * 40)
    
    # Check environment variables
    agent_url = os.getenv("AGENT_BASE_URL", "http://agent:9000")
    print(f"Agent URL: {agent_url}")
    
    openai_key = os.getenv("OPENAI_API_KEY", "not_set")
    print(f"OpenAI Key: {'✅ Set' if openai_key != 'not_set' else '❌ Not set'}")
    
    # Check if running in Docker
    in_docker = os.path.exists('/.dockerenv')
    print(f"Running in Docker: {'✅ Yes' if in_docker else '❌ No'}")


async def main():
    """Main test function"""
    await test_environment_setup()
    await test_agent_integration()


if __name__ == "__main__":
    asyncio.run(main()) 