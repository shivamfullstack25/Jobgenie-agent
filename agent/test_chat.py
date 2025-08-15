#!/usr/bin/env python3
"""
JobGenie Agent API Testing Script
Tests the agent service endpoints with real AI integration.
"""

import asyncio
import json
import os
import sys
import time
from typing import Dict, Any
import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add app to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

class AgentAPITester:
    """Test client for JobGenie Agent API."""
    
    def __init__(self, base_url: str = None, api_key: str = None):
        self.base_url = base_url or os.getenv("AGENT_BASE_URL", "http://localhost:9000")
        self.api_key = api_key or os.getenv("AGENT_API_KEY", "test-key")
        self.headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key
        }

async def test_chat_api():
    """Test the chat API endpoint"""
    
    print("🧪 Testing JobGenie Agent Microservice Chat API")
    print("=" * 50)
    
    # Test data
    test_message = "What are my strengths?"
    
    tester = AgentAPITester()
    
    async with aiohttp.ClientSession(headers=tester.headers) as session:
        try:
            # Test health endpoint first
            print("1️⃣ Testing health endpoint...")
            async with session.get(f"{tester.base_url}/health") as health_response:
                print(f"   Status: {health_response.status}")
                
                if health_response.status == 200:
                    health_data = await health_response.json()
                    print(f"   Service: {health_data.get('service')}")
                    print(f"   Version: {health_data.get('version')}")
                    print("   ✅ Health check passed")
                else:
                    print("   ❌ Health check failed")
                    return
                
                print()
                
                # Test chat endpoint
                print("2️⃣ Testing chat endpoint...")
                chat_payload = {
                    "message": test_message,
                    "conversation_id": "test_conversation"
                }
                
                print(f"   Sending message: '{test_message}'")
                
                async with session.post(
                    f"{tester.base_url}/api/v1/chat",
                    json=chat_payload,
                    timeout=30.0
                ) as chat_response:
                    
                    print(f"   Status: {chat_response.status}")
                    
                    if chat_response.status == 200:
                        chat_data = await chat_response.json()
                        print(f"   Response: {chat_data.get('response', 'No response')}")
                        print(f"   Conversation ID: {chat_data.get('conversation_id')}")
                        print("   ✅ Chat API test passed")
                        
                        # Pretty print the full response
                        print("\n📋 Full Response:")
                        print(json.dumps(chat_data, indent=2))
                        
                    else:
                        print("   ❌ Chat API test failed")
                        try:
                            error_data = await chat_response.json()
                            print(f"   Error: {error_data}")
                        except:
                            print(f"   Error text: {await chat_response.text()}")
                
        except aiohttp.ClientError:
            print("❌ Connection failed - make sure the agent service is running on port 9000")
        except Exception as e:
            print(f"❌ Test failed with error: {e}")

async def main():
    """Main test function"""
    await test_chat_api()

if __name__ == "__main__":
    asyncio.run(main()) 