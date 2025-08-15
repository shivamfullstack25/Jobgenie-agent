from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from typing import Optional
from app.core.security import decode_access_token
from app.core.database import get_session
from app.models.user import User
from app.schemas.auth import TokenData

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
    scheme_name="JWT"
)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_session)
) -> User:
    """
    Dependency to get the current authenticated user.
    
    Args:
        token: JWT access token from Authorization header
        db: Database session
    
    Returns:
        Current user instance
    
    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Decode and validate token
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    
    # Extract user email from token
    email: str = payload.get("sub")
    if email is None:
        raise credentials_exception
    
    # Get user from database
    statement = select(User).where(User.email == email)
    user = db.exec(statement).first()
    
    if user is None:
        raise credentials_exception
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to get the current active user.
    
    Args:
        current_user: Current user from get_current_user dependency
    
    Returns:
        Active user instance
    
    Raises:
        HTTPException: If user is not active
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    return current_user


async def get_current_admin_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Dependency to get the current admin user.
    
    Args:
        current_user: Current active user
    
    Returns:
        Admin user instance
    
    Raises:
        HTTPException: If user is not an admin
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


def get_optional_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_session)
) -> Optional[User]:
    """
    Dependency to optionally get the current user (for public endpoints).
    
    Args:
        token: Optional JWT access token
        db: Database session
    
    Returns:
        User instance if authenticated, None otherwise
    """
    if not token:
        return None
    
    try:
        payload = decode_access_token(token)
        if payload is None:
            return None
        
        email: str = payload.get("sub")
        if email is None:
            return None
        
        statement = select(User).where(User.email == email)
        user = db.exec(statement).first()
        
        if user and user.is_active:
            return user
            
    except Exception:
        # Silently fail for optional authentication
        pass
    
    return None


def verify_token_payload(
    token: str = Depends(oauth2_scheme)
) -> TokenData:
    """
    Dependency to verify and extract token payload without database lookup.
    
    Args:
        token: JWT access token
    
    Returns:
        Token data
    
    Raises:
        HTTPException: If token is invalid
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    
    return TokenData(
        email=payload.get("sub"),
        user_id=payload.get("user_id"),
        is_admin=payload.get("is_admin", False),
        exp=payload.get("exp")
    )


# Convenience function for checking permissions
def require_admin_role(user: User) -> bool:
    """
    Check if user has admin role.
    
    Args:
        user: User instance
    
    Returns:
        True if user is admin
    
    Raises:
        HTTPException: If user is not admin
    """
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return True


def require_active_user(user: User) -> bool:
    """
    Check if user is active.
    
    Args:
        user: User instance
    
    Returns:
        True if user is active
    
    Raises:
        HTTPException: If user is not active
    """
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    return True 