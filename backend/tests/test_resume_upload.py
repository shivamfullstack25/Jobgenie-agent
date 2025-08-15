"""Tests for resume upload functionality."""

from io import BytesIO

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_upload_resume_success():
    """Test successful resume upload."""
    # Create a mock text file
    file_content = b"Mock resume content"
    files = {"file": ("test_resume.txt", BytesIO(file_content), "text/plain")}
    
    response = client.post("/api/v1/resumes/upload", files=files)
    
    assert response.status_code == 200
    data = response.json()
    
    assert "id" in data
    assert data["duplicate"] is False
    assert data["filename"] == "test_resume.txt"
    assert "checksum" in data


def test_upload_duplicate_resume():
    """Test uploading the same resume twice."""
    # Create a mock text file
    file_content = b"Mock resume content for duplicate test"
    files = {"file": ("test_resume.txt", BytesIO(file_content), "text/plain")}
    
    # First upload
    response1 = client.post("/api/v1/resumes/upload", files=files)
    assert response1.status_code == 200
    data1 = response1.json()
    assert data1["duplicate"] is False
    
    # Second upload (should be detected as duplicate)
    response2 = client.post("/api/v1/resumes/upload", files=files)
    assert response2.status_code == 200
    data2 = response2.json()
    
    assert data2["duplicate"] is True
    assert data2["id"] == data1["id"]


def test_get_resume_by_id():
    """Test getting resume by ID."""
    # First upload a resume
    file_content = b"Mock resume content for retrieval test"
    files = {"file": ("test_resume.txt", BytesIO(file_content), "text/plain")}
    
    upload_response = client.post("/api/v1/resumes/upload", files=files)
    assert upload_response.status_code == 200
    
    resume_id = upload_response.json()["id"]
    
    # Get the resume
    response = client.get(f"/api/v1/resumes/{resume_id}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == resume_id
    assert data["original_filename"] == "test_resume.txt"
    assert data["content_type"] == "text/plain"
    assert data["size_bytes"] > 0
    assert "checksum_sha256" in data


def test_get_nonexistent_resume():
    """Test getting a resume that doesn't exist."""
    response = client.get("/api/v1/resumes/99999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Resume not found" 