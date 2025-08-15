from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select
from datetime import datetime
from typing import Optional
from app.schemas.auth import (
    UserCreate, UserLogin, Token, AuthResponse, 
    UserResponse, PasswordChange, MessageResponse
)
from app.models.user import User
from app.core.security import (
    hash_password, verify_password, create_access_token_response,
    validate_password_strength
)
from app.core.database import get_session
from app.core.dependencies import get_current_user, get_current_admin_user

router = APIRouter(tags=["Authentication"])


@router.post("/register", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreate, 
    db: Session = Depends(get_session)
):
    """
    Register a new user account.
    
    Args:
        user_data: User registration data
        db: Database session
    
    Returns:
        Success message
    
    Raises:
        HTTPException: If email/username already exists or password is weak
    """
    # Check if email already exists
    existing_user = db.execute(
        select(User).where(User.email == user_data.email)
    ).scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address is already registered"
        )
    
    # Check if username already exists
    existing_username = db.execute(
        select(User).where(User.username == user_data.username)
    ).scalar_one_or_none()
    
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken"
        )
    
    # Validate password strength
    is_valid, issues = validate_password_strength(user_data.password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password validation failed: {'; '.join(issues)}"
        )
    
    # Hash password and create user
    hashed_password = hash_password(user_data.password)
    
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password,
        is_admin=False,  # New users are not admin by default
        is_active=True,
        created_at=datetime.utcnow()
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    return MessageResponse(message="User registered successfully")


@router.post("/login", response_model=AuthResponse)
async def login_user(
    login_data: UserLogin,
    db: Session = Depends(get_session)
):
    """
    Authenticate user and return JWT token.
    
    Args:
        login_data: User login credentials
        db: Database session
    
    Returns:
        Authentication response with token and user data
    
    Raises:
        HTTPException: If credentials are invalid
    """
    # Find user by email
    user = db.execute(
        select(User).where(User.email == login_data.email)
    ).scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    
    # Update last login time
    user.last_login = datetime.utcnow()
    db.add(user)
    db.commit()
    
    # Create token response
    user_dict = {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "is_admin": user.is_admin
    }
    
    token_data = create_access_token_response(user_dict)
    
    return AuthResponse(
        message="Login successful",
        user=UserResponse.from_orm(user),
        token=Token(**token_data)
    )


@router.post("/login/form", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_session)
):
    """
    OAuth2 compatible token endpoint for form-based login.
    
    Args:
        form_data: OAuth2 form data (username=email, password)
        db: Database session
    
    Returns:
        JWT token
    
    Raises:
        HTTPException: If credentials are invalid
    """
    # Find user by email (username field contains email)
    user = db.execute(
        select(User).where(User.email == form_data.username)
    ).scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.add(user)
    db.commit()
    
    # Create token
    user_dict = {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "is_admin": user.is_admin
    }
    
    token_data = create_access_token_response(user_dict)
    return Token(**token_data)


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user information.
    
    Args:
        current_user: Current authenticated user
    
    Returns:
        Current user data
    """
    return UserResponse.from_orm(current_user)


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """
    Update current user information.
    
    Args:
        user_update: User update data
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Updated user data
    """
    # Update allowed fields
    allowed_fields = {"username"}
    
    for field, value in user_update.items():
        if field in allowed_fields and value is not None:
            setattr(current_user, field, value)
    
    current_user.updated_at = datetime.utcnow()
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    
    return UserResponse.from_orm(current_user)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session)
):
    """
    Change user password.
    
    Args:
        password_data: Password change data
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Success message
    
    Raises:
        HTTPException: If current password is incorrect or new password is weak
    """
    # Verify current password
    if not verify_password(password_data.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    # Validate new password strength
    is_valid, issues = validate_password_strength(password_data.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"New password validation failed: {'; '.join(issues)}"
        )
    
    # Update password
    current_user.hashed_password = hash_password(password_data.new_password)
    current_user.updated_at = datetime.utcnow()
    
    db.add(current_user)
    db.commit()
    
    return MessageResponse(message="Password changed successfully")


# Admin-only endpoints
@router.get("/users", response_model=list[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
):
    """
    List all users (admin only).
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        admin_user: Current admin user
        db: Database session
    
    Returns:
        List of users
    """
    statement = select(User).offset(skip).limit(limit)
    users = db.execute(statement).scalars().all()
    return [UserResponse.from_orm(user) for user in users]


@router.put("/users/{user_id}/toggle-admin", response_model=UserResponse)
async def toggle_user_admin_status(
    user_id: int,
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
):
    """
    Toggle user admin status (admin only).
    
    Args:
        user_id: User ID to toggle
        admin_user: Current admin user
        db: Database session
    
    Returns:
        Updated user data
    
    Raises:
        HTTPException: If user not found
    """
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    user.is_admin = not user.is_admin
    user.updated_at = datetime.utcnow()
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return UserResponse.from_orm(user)


@router.put("/users/{user_id}/toggle-active", response_model=UserResponse)
async def toggle_user_active_status(
    user_id: int,
    admin_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_session)
):
    """
    Toggle user active status (admin only).
    
    Args:
        user_id: User ID to toggle
        admin_user: Current admin user
        db: Database session
    
    Returns:
        Updated user data
    
    Raises:
        HTTPException: If user not found or trying to deactivate self
    """
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Prevent admin from deactivating themselves
    if user.id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )
    
    user.is_active = not user.is_active
    user.updated_at = datetime.utcnow()
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return UserResponse.from_orm(user) 