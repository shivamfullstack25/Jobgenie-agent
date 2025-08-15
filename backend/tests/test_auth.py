import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool
import os

# Set testing environment
os.environ["TESTING"] = "1"

from app.main import app
from app.core.database import get_session
from app.models.user import User
from app.core.security import hash_password


# Test database setup
@pytest.fixture(name="session")
def session_fixture():
    """Create test database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    """Create test client with database session override."""
    def get_session_override():
        return session
    
    app.dependency_overrides[get_session] = get_session_override
    
    with TestClient(app) as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture(name="test_user")
def test_user_fixture(session: Session):
    """Create a test user in the database."""
    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password=hash_password("testpassword123"),
        is_admin=False,
        is_active=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture(name="admin_user")
def admin_user_fixture(session: Session):
    """Create an admin user in the database."""
    user = User(
        username="adminuser",
        email="admin@example.com",
        hashed_password=hash_password("adminpassword123"),
        is_admin=True,
        is_active=True
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


class TestUserRegistration:
    """Test user registration functionality."""
    
    def test_register_user_success(self, client: TestClient):
        """Test successful user registration."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "SecurePassword123!"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["message"] == "User registered successfully"
    
    def test_register_user_duplicate_email(self, client: TestClient, test_user: User):
        """Test registration with duplicate email."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "anotheruser",
                "email": test_user.email,  # Same email
                "password": "SecurePassword123!"
            }
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Email address is already registered" in data["detail"]
    
    def test_register_user_duplicate_username(self, client: TestClient, test_user: User):
        """Test registration with duplicate username."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": test_user.username,  # Same username
                "email": "another@example.com",
                "password": "SecurePassword123!"
            }
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Username is already taken" in data["detail"]
    
    def test_register_user_weak_password(self, client: TestClient):
        """Test registration with weak password."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "weakpassuser",
                "email": "weak@example.com",
                "password": "123"  # Too weak
            }
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Password validation failed" in data["detail"]
    
    def test_register_user_invalid_email(self, client: TestClient):
        """Test registration with invalid email format."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "invalidemailuser",
                "email": "not-an-email",
                "password": "SecurePassword123!"
            }
        )
        
        assert response.status_code == 422  # Validation error


class TestUserLogin:
    """Test user login functionality."""
    
    def test_login_success(self, client: TestClient, test_user: User):
        """Test successful login."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "testpassword123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Login successful"
        assert "token" in data
        assert data["token"]["access_token"]
        assert data["token"]["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["email"] == test_user.email
    
    def test_login_invalid_email(self, client: TestClient):
        """Test login with invalid email."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "anypassword"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid email or password" in data["detail"]
    
    def test_login_invalid_password(self, client: TestClient, test_user: User):
        """Test login with invalid password."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "wrongpassword"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert "Invalid email or password" in data["detail"]
    
    def test_login_inactive_user(self, client: TestClient, session: Session):
        """Test login with inactive user."""
        # Create inactive user
        inactive_user = User(
            username="inactiveuser",
            email="inactive@example.com",
            hashed_password=hash_password("password123"),
            is_admin=False,
            is_active=False  # Inactive
        )
        session.add(inactive_user)
        session.commit()
        
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": inactive_user.email,
                "password": "password123"
            }
        )
        
        assert response.status_code == 403
        data = response.json()
        assert "User account is deactivated" in data["detail"]


class TestOAuth2Login:
    """Test OAuth2 form-based login."""
    
    def test_oauth2_login_success(self, client: TestClient, test_user: User):
        """Test OAuth2 form login success."""
        response = client.post(
            "/api/v1/auth/login/form",
            data={
                "username": test_user.email,  # OAuth2 uses username field for email
                "password": "testpassword123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["access_token"]
        assert data["token_type"] == "bearer"


class TestProtectedEndpoints:
    """Test protected endpoint access."""
    
    def get_auth_headers(self, client: TestClient, user: User, password: str) -> dict:
        """Helper to get authentication headers."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": password}
        )
        token = response.json()["token"]["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_get_current_user_success(self, client: TestClient, test_user: User):
        """Test getting current user information."""
        headers = self.get_auth_headers(client, test_user, "testpassword123")
        
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["username"] == test_user.username
        assert data["is_admin"] == test_user.is_admin
    
    def test_get_current_user_unauthorized(self, client: TestClient):
        """Test accessing protected endpoint without token."""
        response = client.get("/api/v1/auth/me")
        
        assert response.status_code == 401
    
    def test_get_current_user_invalid_token(self, client: TestClient):
        """Test accessing protected endpoint with invalid token."""
        headers = {"Authorization": "Bearer invalid-token"}
        
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
    
    def test_admin_endpoint_access(self, client: TestClient, admin_user: User):
        """Test admin endpoint access with admin user."""
        headers = self.get_auth_headers(client, admin_user, "adminpassword123")
        
        response = client.get("/api/v1/admin/summary", headers=headers)
        
        assert response.status_code == 200
    
    def test_admin_endpoint_forbidden(self, client: TestClient, test_user: User):
        """Test admin endpoint access with regular user."""
        headers = self.get_auth_headers(client, test_user, "testpassword123")
        
        response = client.get("/api/v1/admin/summary", headers=headers)
        
        assert response.status_code == 403
        data = response.json()
        assert "Admin privileges required" in data["detail"]


class TestPasswordChange:
    """Test password change functionality."""
    
    def get_auth_headers(self, client: TestClient, user: User, password: str) -> dict:
        """Helper to get authentication headers."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": password}
        )
        token = response.json()["token"]["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_change_password_success(self, client: TestClient, test_user: User):
        """Test successful password change."""
        headers = self.get_auth_headers(client, test_user, "testpassword123")
        
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "testpassword123",
                "new_password": "NewSecurePassword123!"
            },
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Password changed successfully"
        
        # Test login with new password
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "NewSecurePassword123!"
            }
        )
        assert login_response.status_code == 200
    
    def test_change_password_wrong_current(self, client: TestClient, test_user: User):
        """Test password change with wrong current password."""
        headers = self.get_auth_headers(client, test_user, "testpassword123")
        
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "wrongpassword",
                "new_password": "NewSecurePassword123!"
            },
            headers=headers
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Current password is incorrect" in data["detail"]
    
    def test_change_password_weak_new(self, client: TestClient, test_user: User):
        """Test password change with weak new password."""
        headers = self.get_auth_headers(client, test_user, "testpassword123")
        
        response = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": "testpassword123",
                "new_password": "123"  # Too weak
            },
            headers=headers
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "New password validation failed" in data["detail"]


class TestAdminUserManagement:
    """Test admin user management endpoints."""
    
    def get_admin_headers(self, client: TestClient, admin_user: User) -> dict:
        """Helper to get admin authentication headers."""
        response = client.post(
            "/api/v1/auth/login",
            json={"email": admin_user.email, "password": "adminpassword123"}
        )
        token = response.json()["token"]["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_list_users(self, client: TestClient, admin_user: User, test_user: User):
        """Test listing users as admin."""
        headers = self.get_admin_headers(client, admin_user)
        
        response = client.get("/api/v1/auth/users", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2  # At least admin and test user
    
    def test_toggle_admin_status(self, client: TestClient, admin_user: User, test_user: User):
        """Test toggling user admin status."""
        headers = self.get_admin_headers(client, admin_user)
        
        response = client.put(
            f"/api/v1/auth/users/{test_user.id}/toggle-admin",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_admin"] == True  # Should be toggled to admin
    
    def test_toggle_active_status(self, client: TestClient, admin_user: User, test_user: User):
        """Test toggling user active status."""
        headers = self.get_admin_headers(client, admin_user)
        
        response = client.put(
            f"/api/v1/auth/users/{test_user.id}/toggle-active",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_active"] == False  # Should be toggled to inactive
    
    def test_cannot_deactivate_self(self, client: TestClient, admin_user: User):
        """Test that admin cannot deactivate themselves."""
        headers = self.get_admin_headers(client, admin_user)
        
        response = client.put(
            f"/api/v1/auth/users/{admin_user.id}/toggle-active",
            headers=headers
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "Cannot deactivate your own account" in data["detail"]


# Integration tests
def test_complete_auth_flow(client: TestClient):
    """Test complete authentication flow."""
    # 1. Register user
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "flowtest",
            "email": "flowtest@example.com",
            "password": "FlowTestPassword123!"
        }
    )
    assert register_response.status_code == 201
    
    # 2. Login
    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "flowtest@example.com",
            "password": "FlowTestPassword123!"
        }
    )
    assert login_response.status_code == 200
    token = login_response.json()["token"]["access_token"]
    
    # 3. Access protected endpoint
    headers = {"Authorization": f"Bearer {token}"}
    me_response = client.get("/api/v1/auth/me", headers=headers)
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "flowtest@example.com"
    
    # 4. Change password
    change_response = client.post(
        "/api/v1/auth/change-password",
        json={
            "current_password": "FlowTestPassword123!",
            "new_password": "NewFlowTestPassword456!"
        },
        headers=headers
    )
    assert change_response.status_code == 200
    
    # 5. Login with new password
    new_login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "flowtest@example.com",
            "password": "NewFlowTestPassword456!"
        }
    )
    assert new_login_response.status_code == 200 