#!/usr/bin/env python3
"""
JobGenie Chat API Testing Script
Comprehensive testing for the chat functionality with real OpenAI integration.
"""

import asyncio
import json
import os
import sys
import time
from typing import Dict, List, Optional, Any
import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ChatAPITester:
    """Test client for JobGenie Chat API."""
    
    def __init__(self, base_url: str = None, auth_token: str = None):
        self.base_url = base_url or os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
        self.headers = {
            "Content-Type": "application/json"
        }
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"
    
    def test_capabilities(self) -> Dict[str, Any]:
        """Test the chat capabilities endpoint."""
        print("🔍 Testing chat capabilities...")
        
        response = requests.get(
            f"{self.base_url}/api/v1/chat/capabilities",
            headers=self.headers
        )
        
        if response.status_code == 200:
            capabilities = response.json()
            print("✅ Chat capabilities retrieved successfully!")
            print(f"📋 Features: {len(capabilities['features'])} available")
            print(f"🎯 Topics: {len(capabilities['supported_topics'])} supported")
            print(f"🤖 Models: {', '.join(capabilities['ai_models'])}")
            return capabilities
        else:
            print(f"❌ Failed to get capabilities: {response.status_code}")
            print(f"Error: {response.text}")
            return {}
    
    def test_chat_message(self, message: str, conversation_id: str = None) -> Dict[str, Any]:
        """Test sending a chat message."""
        print(f"💬 Testing chat message: '{message[:50]}...'")
        
        payload = {
            "message": message,
            "include_job_insights": True,
            "include_activity_history": True
        }
        
        if conversation_id:
            payload["conversation_id"] = conversation_id
        
        response = requests.post(
            f"{self.base_url}/api/v1/chat/",
            headers=self.headers,
            json=payload
        )
        
        if response.status_code == 200:
            chat_response = response.json()
            print("✅ Chat response received successfully!")
            print(f"🤖 Response: {chat_response['response'][:100]}...")
            print(f"⏱️  Processing time: {chat_response['processing_time']:.2f}s")
            print(f"💡 Suggestions: {len(chat_response['suggestions'])} provided")
            return chat_response
        else:
            print(f"❌ Failed to send message: {response.status_code}")
            print(f"Error: {response.text}")
            return {}
    
    def test_chat_history(self) -> Dict[str, Any]:
        """Test retrieving chat history."""
        print("📚 Testing chat history retrieval...")
        
        response = requests.get(
            f"{self.base_url}/api/v1/chat/history",
            headers=self.headers
        )
        
        if response.status_code == 200:
            history = response.json()
            print("✅ Chat history retrieved successfully!")
            print(f"💬 Conversations: {len(history)} found")
            return history
        else:
            print(f"❌ Failed to get history: {response.status_code}")
            print(f"Error: {response.text}")
            return {}
    
    def test_streaming_chat(self, message: str):
        """Test streaming chat functionality."""
        print(f"🔄 Testing streaming chat: '{message[:50]}...'")
        
        payload = {
            "message": message,
            "include_job_insights": True
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/v1/chat/stream",
                headers=self.headers,
                json=payload,
                stream=True
            )
            
            if response.status_code == 200:
                print("✅ Streaming response started!")
                print("🔄 Response chunks:")
                
                for line in response.iter_lines():
                    if line:
                        line_str = line.decode('utf-8')
                        if line_str.startswith('data: '):
                            data = line_str[6:]  # Remove 'data: ' prefix
                            try:
                                chunk = json.loads(data)
                                if chunk.get("type") == "token":
                                    print(chunk["token"], end="", flush=True)
                                elif chunk.get("type") == "complete":
                                    print(f"\n✅ Streaming completed! Conversation ID: {chunk.get('conversation_id')}")
                                elif chunk.get("type") == "error":
                                    print(f"\n❌ Streaming error: {chunk.get('error')}")
                            except json.JSONDecodeError:
                                print(f"Invalid JSON: {data}")
            else:
                print(f"❌ Failed to start streaming: {response.status_code}")
                print(f"Error: {response.text}")
                
        except Exception as e:
            print(f"❌ Streaming test failed: {str(e)}")
    
    def run_comprehensive_test(self):
        """Run a comprehensive test of all chat functionality."""
        print("🚀 Starting comprehensive JobGenie Chat API test...\n")
        
        # Test 1: Capabilities
        capabilities = self.test_capabilities()
        print()
        
        # Test 2: Basic chat message
        response1 = self.test_chat_message("What are my top strengths based on my resume?")
        conversation_id = response1.get("conversation_id")
        print()
        
        # Test 3: Follow-up message in same conversation
        if conversation_id:
            response2 = self.test_chat_message(
                "How can I improve my job search strategy?", 
                conversation_id=conversation_id
            )
            print()
        
        # Test 4: Chat history
        history = self.test_chat_history()
        print()
        
        # Test 5: Streaming (if supported)
        if "streaming" in str(capabilities):
            self.test_streaming_chat("Give me career advice for transitioning to a senior role")
            print()
        
        print("🎉 Comprehensive test completed!")


def main():
    """Main test function."""
    print("JobGenie Chat API Tester")
    print("=" * 40)
    
    # Configure the tester
    tester = ChatAPITester(
        base_url="http://localhost:8000",
        auth_token="your_test_token_here"  # Replace with actual token
    )
    
    # Run tests
    try:
        tester.run_comprehensive_test()
    except KeyboardInterrupt:
        print("\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n💥 Test failed with error: {str(e)}")


if __name__ == "__main__":
    main() 