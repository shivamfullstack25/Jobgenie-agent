"""Tests for resume upload caching functionality."""

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.cache import cache_delete
from app.main import app

client = TestClient(app)

# Test resume content
TEST_RESUME_CONTENT = """John Doe
Email: johndoe@example.com
Phone: +1 (555) 123-4567
Skills: Python, FastAPI; SQL / Docker
Experience: 5 years in backend development
Education: B.Tech in Computer Science
Location: Bangalore, India
"""


@pytest.mark.asyncio
async def test_upload_caching():
    """Test that duplicate uploads return cached response."""
    # Create temporary text file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(TEST_RESUME_CONTENT)
        temp_path = f.name
    
    try:
        # First upload
        with open(temp_path, 'rb') as file:
            response1 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_cache.txt", file, "text/plain")}
            )
        
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["duplicate"] is False
        assert data1["cached"] is False
        
        # Second upload (should be cached)
        with open(temp_path, 'rb') as file:
            response2 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_cache.txt", file, "text/plain")}
            )
        
        assert response2.status_code == 200
        data2 = response2.json()
        
        # Should return cached result
        assert data2["duplicate"] is True
        assert data2["cached"] is True
        assert data2["id"] == data1["id"]
        
    finally:
        # Clean up
        Path(temp_path).unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_cache_clear_and_reupload():
    """Test upload after clearing cache."""
    # Create temporary text file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(TEST_RESUME_CONTENT)
        temp_path = f.name
    
    try:
        # First upload to get checksum
        with open(temp_path, 'rb') as file:
            response1 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_clear_cache.txt", file, "text/plain")}
            )
        
        assert response1.status_code == 200
        data1 = response1.json()
        checksum = data1["checksum"]
        
        # Clear cache
        await cache_delete(f"resume:{checksum}")
        
        # Upload again (should not be cached)
        with open(temp_path, 'rb') as file:
            response2 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_clear_cache.txt", file, "text/plain")}
            )
        
        assert response2.status_code == 200
        data2 = response2.json()
        
        # Should still be a duplicate but not cached
        assert data2["duplicate"] is True
        assert data2["cached"] is False
        assert data2["id"] == data1["id"]
        
    finally:
        # Clean up
        Path(temp_path).unlink(missing_ok=True)


def test_upload_different_files_no_cache():
    """Test that different files don't share cache."""
    # Create two different temporary text files
    content1 = "John Doe - Software Engineer"
    content2 = "Jane Smith - Data Scientist"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f1:
        f1.write(content1)
        temp_path1 = f1.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f2:
        f2.write(content2)
        temp_path2 = f2.name
    
    try:
        # Upload first file
        with open(temp_path1, 'rb') as file:
            response1 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("resume1.txt", file, "text/plain")}
            )
        
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["cached"] is False
        
        # Upload second file (different content)
        with open(temp_path2, 'rb') as file:
            response2 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("resume2.txt", file, "text/plain")}
            )
        
        assert response2.status_code == 200
        data2 = response2.json()
        
        # Should be different resumes, neither cached from the other
        assert data2["cached"] is False
        assert data2["duplicate"] is False
        assert data2["id"] != data1["id"]
        assert data2["checksum"] != data1["checksum"]
        
    finally:
        # Clean up
        Path(temp_path1).unlink(missing_ok=True)
        Path(temp_path2).unlink(missing_ok=True) 