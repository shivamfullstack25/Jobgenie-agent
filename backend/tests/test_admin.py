"""Tests for admin dashboard functionality."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.admin.admin_service import get_user_summary, get_system_health, get_analytics_data

client = TestClient(app)


class TestAdminRoutes:
    """Test admin API routes."""
    
    def test_admin_summary(self):
        """Test admin summary endpoint."""
        response = client.get("/api/v1/admin/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_resumes" in data
        assert "total_users" in data
        assert "total_applications" in data
        assert "parsed_resumes" in data
        assert "today_resumes" in data
        assert "online_users" in data
        assert "last_updated" in data
        
        # Verify data types
        assert isinstance(data["total_resumes"], int)
        assert isinstance(data["total_users"], int)
        assert isinstance(data["total_applications"], int)
        assert isinstance(data["online_users"], int)
    
    def test_system_health(self):
        """Test system health endpoint."""
        response = client.get("/api/v1/admin/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "database" in data
        assert "firebase" in data
        assert "presence" in data
        assert "timestamp" in data
        
        # Verify database health structure
        assert "status" in data["database"]
        assert "connected" in data["database"]
        
        # Verify Firebase health structure
        assert "status" in data["firebase"]
        assert "connected" in data["firebase"]
    
    def test_analytics_endpoint(self):
        """Test analytics endpoint."""
        response = client.get("/api/v1/admin/analytics?days=7")
        assert response.status_code == 200
        
        data = response.json()
        assert "daily_uploads" in data
        assert "file_type_distribution" in data
        assert "parsing_success_rate" in data
        assert "total_resumes" in data
        assert "parsed_resumes" in data
        assert "date_range" in data
        
        # Verify daily uploads structure
        assert isinstance(data["daily_uploads"], list)
        if data["daily_uploads"]:
            upload_entry = data["daily_uploads"][0]
            assert "date" in upload_entry
            assert "uploads" in upload_entry
    
    def test_analytics_invalid_days(self):
        """Test analytics endpoint with invalid days parameter."""
        response = client.get("/api/v1/admin/analytics?days=0")
        assert response.status_code == 400
        
        response = client.get("/api/v1/admin/analytics?days=400")
        assert response.status_code == 400
    
    def test_recent_resumes(self):
        """Test recent resumes endpoint."""
        response = client.get("/api/v1/admin/resumes/recent?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert len(data) <= 5
        
        # If there are resumes, verify structure
        if data:
            resume = data[0]
            assert "id" in resume
            assert "filename" in resume
            assert "uploaded_at" in resume
            assert "size_bytes" in resume
            assert "content_type" in resume
            assert "parsed" in resume
    
    def test_recent_resumes_invalid_limit(self):
        """Test recent resumes endpoint with invalid limit."""
        response = client.get("/api/v1/admin/resumes/recent?limit=0")
        assert response.status_code == 400
        
        response = client.get("/api/v1/admin/resumes/recent?limit=150")
        assert response.status_code == 400
    
    def test_online_users(self):
        """Test online users endpoint."""
        response = client.get("/api/v1/admin/presence/online")
        assert response.status_code == 200
        
        data = response.json()
        assert "count" in data
        assert "user_ids" in data
        assert "timestamp" in data
        
        assert isinstance(data["count"], int)
        assert isinstance(data["user_ids"], list)
        assert data["count"] == len(data["user_ids"])
    
    @patch('app.realtime.presence.get_user_presence')
    def test_user_presence(self, mock_get_presence):
        """Test user presence endpoint."""
        # Mock presence data
        mock_get_presence.return_value = {
            "status": "online",
            "last_seen": "2024-01-15T10:30:00",
            "timestamp": 1705315800.0
        }
        
        response = client.get("/api/v1/admin/presence/test_user")
        assert response.status_code == 200
        
        data = response.json()
        assert "user_id" in data
        assert "presence" in data
        assert data["user_id"] == "test_user"
        assert data["presence"]["status"] == "online"
    
    @patch('app.realtime.presence.get_user_presence')
    def test_user_presence_not_found(self, mock_get_presence):
        """Test user presence endpoint when user not found."""
        mock_get_presence.return_value = None
        
        response = client.get("/api/v1/admin/presence/nonexistent_user")
        assert response.status_code == 404
    
    @patch('app.admin.admin_service.send_system_notification')
    def test_send_notification(self, mock_send_notification):
        """Test send notification endpoint."""
        mock_send_notification.return_value = 3
        
        notification_data = {
            "title": "System Maintenance",
            "message": "Scheduled maintenance in 1 hour",
            "notification_type": "system_update"
        }
        
        response = client.post("/api/v1/admin/notifications/send", json=notification_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "title" in data
        assert "message" in data
        assert "type" in data
        assert "users_notified" in data
        assert "success" in data
        
        assert data["users_notified"] == 3
        assert data["success"] is True
    
    def test_send_notification_empty_fields(self):
        """Test send notification with empty title or message."""
        notification_data = {
            "title": "",
            "message": "Test message"
        }
        
        response = client.post("/api/v1/admin/notifications/send", json=notification_data)
        assert response.status_code == 400
        
        notification_data = {
            "title": "Test title",
            "message": ""
        }
        
        response = client.post("/api/v1/admin/notifications/send", json=notification_data)
        assert response.status_code == 400
    
    def test_cleanup_system(self):
        """Test system cleanup endpoint."""
        response = client.post("/api/v1/admin/cleanup")
        assert response.status_code == 200
        
        data = response.json()
        assert "cleaned_presence_entries" in data
        assert "timestamp" in data
        
        assert isinstance(data["cleaned_presence_entries"], int)
    
    def test_detailed_stats(self):
        """Test detailed stats endpoint."""
        response = client.get("/api/v1/admin/stats/detailed")
        assert response.status_code == 200
        
        data = response.json()
        assert "summary" in data
        assert "health" in data
        assert "recent_resumes" in data
        assert "online_users" in data
        assert "timestamp" in data
        
        # Verify nested structures
        assert "total_resumes" in data["summary"]
        assert "database" in data["health"]
        assert isinstance(data["recent_resumes"], list)
        assert "count" in data["online_users"]
    
    def test_notification_types(self):
        """Test notification types endpoint."""
        response = client.get("/api/v1/admin/notifications/types")
        assert response.status_code == 200
        
        data = response.json()
        assert "types" in data
        assert isinstance(data["types"], list)
        
        # Verify structure of notification types
        if data["types"]:
            notification_type = data["types"][0]
            assert "value" in notification_type
            assert "label" in notification_type
            assert "description" in notification_type


class TestAdminService:
    """Test admin service functions."""
    
    @patch('app.admin.admin_service.get_engine')
    def test_get_user_summary_success(self, mock_get_engine):
        """Test successful user summary generation."""
        # Mock database session and queries
        mock_session = MagicMock()
        mock_engine = MagicMock()
        mock_engine.__enter__ = MagicMock(return_value=mock_session)
        mock_engine.__exit__ = MagicMock(return_value=None)
        mock_get_engine.return_value = mock_engine
        
        # Mock database query results
        mock_session.exec.side_effect = [10, 8, 2]  # resume_count, parsed_count, today_count
        
        with patch('app.admin.admin_service.get_online_users', return_value=['user1', 'user2']):
            result = get_user_summary()
        
        assert result["total_resumes"] == 10
        assert result["parsed_resumes"] == 8
        assert result["today_resumes"] == 2
        assert result["online_users"] == 2
        assert "last_updated" in result
    
    @patch('app.admin.admin_service.get_engine')
    def test_get_user_summary_error(self, mock_get_engine):
        """Test user summary generation with database error."""
        mock_get_engine.side_effect = Exception("Database connection failed")
        
        result = get_user_summary()
        
        assert result["total_resumes"] == 0
        assert result["total_users"] == 0
        assert result["total_applications"] == 0
        assert "error" in result
    
    @patch('app.admin.admin_service.get_engine')
    @patch('app.realtime.is_firebase_available')
    def test_get_system_health(self, mock_firebase_available, mock_get_engine):
        """Test system health check."""
        # Mock successful database connection
        mock_session = MagicMock()
        mock_engine = MagicMock()
        mock_engine.__enter__ = MagicMock(return_value=mock_session)
        mock_engine.__exit__ = MagicMock(return_value=None)
        mock_get_engine.return_value = mock_engine
        mock_session.exec.return_value.one.return_value = 1
        
        # Mock Firebase availability
        mock_firebase_available.return_value = True
        
        with patch('app.admin.admin_service.cleanup_stale_presence', return_value=2):
            result = get_system_health()
        
        assert result["database"]["status"] == "healthy"
        assert result["database"]["connected"] is True
        assert result["firebase"]["status"] == "healthy"
        assert result["firebase"]["connected"] is True
        assert result["presence"]["cleaned_stale_entries"] == 2
    
    @patch('app.admin.admin_service.get_engine')
    def test_get_analytics_data(self, mock_get_engine):
        """Test analytics data generation."""
        # Mock database session and queries
        mock_session = MagicMock()
        mock_engine = MagicMock()
        mock_engine.__enter__ = MagicMock(return_value=mock_session)
        mock_engine.__exit__ = MagicMock(return_value=None)
        mock_get_engine.return_value = mock_engine
        
        # Mock query results for daily uploads (7 days)
        mock_session.exec.side_effect = [
            1, 2, 0, 1, 3, 1, 2,  # Daily upload counts
            [("application/pdf", 5), ("text/plain", 3)],  # File types
            10, 8  # Total and parsed resume counts
        ]
        
        result = get_analytics_data(7)
        
        assert len(result["daily_uploads"]) == 7
        assert result["file_type_distribution"] == [
            {"type": "application/pdf", "count": 5},
            {"type": "text/plain", "count": 3}
        ]
        assert result["parsing_success_rate"] == 80.0
        assert result["total_resumes"] == 10
        assert result["parsed_resumes"] == 8


@pytest.mark.asyncio
class TestAdminIntegration:
    """Integration tests for admin functionality."""
    
    async def test_admin_workflow(self):
        """Test complete admin workflow."""
        # Test summary
        summary_response = client.get("/api/v1/admin/summary")
        assert summary_response.status_code == 200
        
        # Test health check
        health_response = client.get("/api/v1/admin/health")
        assert health_response.status_code == 200
        
        # Test cleanup
        cleanup_response = client.post("/api/v1/admin/cleanup")
        assert cleanup_response.status_code == 200
        
        # Verify all responses are valid JSON
        summary_data = summary_response.json()
        health_data = health_response.json()
        cleanup_data = cleanup_response.json()
        
        assert all(isinstance(data, dict) for data in [summary_data, health_data, cleanup_data])


class TestAdminErrorHandling:
    """Test error handling in admin functionality."""
    
    @patch('app.admin.admin_service.get_engine')
    def test_database_error_handling(self, mock_get_engine):
        """Test handling of database errors."""
        mock_get_engine.side_effect = Exception("Database error")
        
        response = client.get("/api/v1/admin/summary")
        assert response.status_code == 200  # Should not fail, just return error data
        
        data = response.json()
        assert "error" in data
        assert data["total_resumes"] == 0
    
    def test_invalid_user_presence(self):
        """Test handling of invalid user presence requests."""
        response = client.get("/api/v1/admin/presence/")
        assert response.status_code == 404  # Invalid path
    
    def test_malformed_notification_request(self):
        """Test handling of malformed notification requests."""
        response = client.post("/api/v1/admin/notifications/send", json={})
        assert response.status_code == 422  # Validation error 