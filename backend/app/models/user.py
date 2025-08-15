from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING, Dict, Any
from datetime import datetime
from sqlalchemy import Column, JSON, DateTime

if TYPE_CHECKING:
    from app.models.user_resume import UserResume


class User(SQLModel, table=True):
    """User model for authentication and authorization."""
    
    __tablename__ = "users"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True, min_length=3, max_length=50)
    email: str = Field(index=True, unique=True, max_length=255)
    hashed_password: str = Field(max_length=255)
    is_admin: bool = Field(default=False)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)
    last_login: Optional[datetime] = Field(default=None)
    
    # Profile and personalization fields
    first_name: Optional[str] = Field(
        default=None,
        max_length=50,
        description="User's first name"
    )
    
    last_name: Optional[str] = Field(
        default=None,
        max_length=50,
        description="User's last name"
    )
    
    display_name: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's preferred display name"
    )
    
    bio: Optional[str] = Field(
        default=None,
        max_length=500,
        description="User's professional bio or summary"
    )
    
    avatar_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="URL to user's profile picture/avatar"
    )
    
    avatar_filename: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Original filename of uploaded avatar"
    )
    
    # Job search preferences
    job_preferences: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="User's job search preferences and criteria"
    )
    
    preferred_locations: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="User's preferred job locations"
    )
    
    preferred_job_types: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="User's preferred job types (full-time, part-time, contract, etc.)"
    )
    
    preferred_industries: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="User's preferred industries"
    )
    
    salary_expectations: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON),
        description="User's salary expectations and requirements"
    )
    
    skills: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="User's professional skills and competencies"
    )
    
    # Contact and social information
    phone_number: Optional[str] = Field(
        default=None,
        max_length=20,
        description="User's phone number"
    )
    
    linkedin_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="User's LinkedIn profile URL"
    )
    
    github_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="User's GitHub profile URL"
    )
    
    portfolio_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="User's portfolio or personal website URL"
    )
    
    # Profile completion and status
    profile_completed: bool = Field(
        default=False,
        description="Whether the user has completed their profile setup"
    )
    
    profile_completion_percentage: int = Field(
        default=0,
        ge=0,
        le=100,
        description="Percentage of profile completion"
    )
    
    # Preferences and settings
    notification_preferences: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="User's notification preferences"
    )
    
    privacy_settings: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="User's privacy settings"
    )
    
    # Professional information
    current_position: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's current job title or position"
    )
    
    current_company: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's current company or organization"
    )
    
    years_of_experience: Optional[int] = Field(
        default=None,
        ge=0,
        le=50,
        description="User's years of professional experience"
    )
    
    education_level: Optional[str] = Field(
        default=None,
        max_length=50,
        description="User's highest education level"
    )
    
    # Profile activity tracking
    profile_last_updated: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True)),
        description="When the profile was last updated"
    )
    
    avatar_last_updated: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True)),
        description="When the avatar was last updated"
    )
    
    # Relationships
    resumes: List["UserResume"] = Relationship(back_populates="user")
    
    # Activity logs relationship
    activity_logs: List["UserActivityLog"] = Relationship(
        back_populates="user",
        sa_relationship_kwargs={"lazy": "dynamic", "cascade": "all, delete-orphan"}
    )
    
    # Helper methods
    def get_full_name(self) -> str:
        """Get user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.display_name:
            return self.display_name
        elif self.first_name:
            return self.first_name
        else:
            return self.email.split("@")[0]  # Fallback to email username
    
    def get_display_name(self) -> str:
        """Get user's preferred display name."""
        return self.display_name or self.get_full_name()
    
    def calculate_profile_completion(self) -> int:
        """Calculate profile completion percentage."""
        total_fields = 15
        completed_fields = 0
        
        # Required fields
        if self.email:
            completed_fields += 1
        if self.first_name:
            completed_fields += 1
        if self.last_name:
            completed_fields += 1
        
        # Profile fields
        if self.bio:
            completed_fields += 1
        if self.avatar_url:
            completed_fields += 1
        if self.current_position:
            completed_fields += 1
        if self.current_company:
            completed_fields += 1
        if self.years_of_experience is not None:
            completed_fields += 1
        if self.education_level:
            completed_fields += 1
        
        # Preferences
        if self.preferred_locations:
            completed_fields += 1
        if self.preferred_job_types:
            completed_fields += 1
        if self.skills:
            completed_fields += 1
        
        # Contact info
        if self.phone_number:
            completed_fields += 1
        if self.linkedin_url:
            completed_fields += 1
        if self.portfolio_url:
            completed_fields += 1
        
        percentage = int((completed_fields / total_fields) * 100)
        self.profile_completion_percentage = percentage
        self.profile_completed = percentage >= 80
        
        return percentage
    
    def get_avatar_url(self, default_size: int = 150) -> str:
        """Get avatar URL with fallback to gravatar."""
        if self.avatar_url:
            return self.avatar_url
        
        # Fallback to Gravatar
        import hashlib
        email_hash = hashlib.md5(self.email.lower().encode()).hexdigest()
        return f"https://www.gravatar.com/avatar/{email_hash}?s={default_size}&d=identicon"
    
    def has_complete_job_preferences(self) -> bool:
        """Check if user has complete job preferences."""
        return bool(
            self.preferred_locations and
            self.preferred_job_types and
            self.skills
        )
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": 1,
                "username": "john_doe",
                "email": "john.doe@example.com",
                "is_admin": False,
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "last_login": "2024-01-15T12:00:00Z"
            }
        }


class UserPublic(SQLModel):
    """Public user data without sensitive information."""
    
    id: int
    username: str
    email: str
    is_admin: bool
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class UserCreate(SQLModel):
    """Schema for creating a new user."""
    
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(SQLModel):
    """Schema for updating user information."""
    
    username: Optional[str] = Field(default=None, min_length=3, max_length=50)
    email: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[bool] = Field(default=None)
    is_admin: Optional[bool] = Field(default=None) 