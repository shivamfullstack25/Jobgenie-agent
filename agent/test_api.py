#!/usr/bin/env python3
"""
Simple test for JobGenie Agent API
"""

import asyncio
import json
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_basic_functionality():
    """Test basic app functionality without external dependencies"""
    
    print("🧪 Testing JobGenie Agent Basic Functionality")
    print("=" * 50)
    
    try:
        # Test 1: Import the main app
        print("1️⃣ Testing imports...")
        from app.main import app
        from app.core.config import get_settings
        print("   ✅ All imports successful")
        
        # Test 2: Check settings
        print("2️⃣ Testing configuration...")
        settings = get_settings()
        print(f"   App: {settings.app_name}")
        print(f"   Port: {settings.port}")
        print("   ✅ Configuration loaded")
        
        # Test 3: Check app creation
        print("3️⃣ Testing FastAPI app...")
        print(f"   Title: {app.title}")
        print(f"   Version: {app.version}")
        print("   ✅ FastAPI app created")
        
        print("\n🎉 All basic tests passed!")
        print("🐳 Ready for Docker build and deployment")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_basic_functionality()) 