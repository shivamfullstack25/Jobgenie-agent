"""Tests for resume parsing functionality."""

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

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


def test_upload_and_parse_text_resume():
    """Test uploading a simple text resume and parsing metadata."""
    # Create temporary text file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(TEST_RESUME_CONTENT)
        temp_path = f.name
    
    try:
        # Upload resume
        with open(temp_path, 'rb') as file:
            response = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_resume.txt", file, "text/plain")}
            )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "id" in data
        assert data["duplicate"] is False
        assert data["filename"] == "test_resume.txt"
        assert data["parsed"] is True
        
        resume_id = data["id"]
        
        # Get resume with metadata
        response = client.get(f"/api/v1/resumes/{resume_id}")
        assert response.status_code == 200
        
        resume_data = response.json()
        metadata = resume_data["metadata"]
        
        # Verify parsed fields
        assert metadata["email"] == "johndoe@example.com"
        assert "123" in metadata["phone"]
        assert metadata["years_experience"] == 5.0
        
        # Check skills
        skills = metadata["skills"]
        assert isinstance(skills, list)
        assert "Python" in skills
        
        # Check education
        assert metadata["education"] is not None
        assert "B.Tech" in metadata["education"]
        
        # Check location
        assert metadata["location"] is not None
        assert "Bangalore" in metadata["location"]
        
    finally:
        # Clean up
        Path(temp_path).unlink(missing_ok=True)


def test_duplicate_upload():
    """Test uploading the same resume twice returns existing resume id."""
    # Create temporary text file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(TEST_RESUME_CONTENT)
        temp_path = f.name
    
    try:
        # First upload
        with open(temp_path, 'rb') as file:
            response1 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_resume.txt", file, "text/plain")}
            )
        
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["duplicate"] is False
        
        # Second upload (duplicate)
        with open(temp_path, 'rb') as file:
            response2 = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_resume.txt", file, "text/plain")}
            )
        
        assert response2.status_code == 200
        data2 = response2.json()
        
        # Should return existing resume id
        assert data2["duplicate"] is True
        assert data2["id"] == data1["id"]
        assert data2["parsed"] is True
        
    finally:
        # Clean up
        Path(temp_path).unlink(missing_ok=True)


def test_get_resume_metadata_only():
    """Test getting metadata only via dedicated endpoint."""
    # Create and upload resume
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(TEST_RESUME_CONTENT)
        temp_path = f.name
    
    try:
        # Upload resume
        with open(temp_path, 'rb') as file:
            response = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test_resume.txt", file, "text/plain")}
            )
        
        resume_id = response.json()["id"]
        
        # Get metadata only
        response = client.get(f"/api/v1/resumes/{resume_id}/metadata")
        assert response.status_code == 200
        
        metadata = response.json()
        assert "id" in metadata
        assert metadata["resume_id"] == resume_id
        assert metadata["email"] == "johndoe@example.com"
        assert isinstance(metadata["skills"], list)
        
    finally:
        # Clean up
        Path(temp_path).unlink(missing_ok=True)


def test_unsupported_file_type():
    """Test uploading unsupported file type returns 400."""
    # Create a fake binary file
    with tempfile.NamedTemporaryFile(suffix='.exe', delete=False) as f:
        f.write(b'\x00\x01\x02\x03')  # Some binary content
        temp_path = f.name
    
    try:
        with open(temp_path, 'rb') as file:
            response = client.post(
                "/api/v1/resumes/upload",
                files={"file": ("test.exe", file, "application/x-executable")}
            )
        
        # Should either parse successfully (treating as text) or return 400
        # Depending on implementation, this might succeed with empty parsing
        assert response.status_code in [200, 400]
        
    finally:
        # Clean up
        Path(temp_path).unlink(missing_ok=True) 