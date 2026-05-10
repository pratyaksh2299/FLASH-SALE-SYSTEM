from sqlalchemy import Column, ForeignKey, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from shared.database import Base
import enum
 
class UserRole(str, enum.Enum):
    user  = "user"   # regular buyer
    admin = "admin"  # can add/edit products
 
class User(Base):
    __tablename__ = "users"
 
    id             = Column(Integer, primary_key=True, index=True)
    email          = Column(String(255), unique=True, nullable=False, index=True)
    username       = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role           = Column(String(20), default="user", nullable=False)
    # role: "user" or "admin"
    is_active      = Column(Boolean, default=True)
    # is_active=False means account is banned/suspended
    created_at     = Column(DateTime, server_default=func.now())
    last_login     = Column(DateTime, nullable=True)
 
    #ORM relationship: User has MANY RefreshTokens
    # cascade="all, delete-orphan" → delete user → all tokens deleted
    # passive_deletes=True → let DB handle the CASCADE (via FK)

    refresh_tokens = relationship(
            "RefreshToken",
            back_populates="user",
            cascade="all, delete-orphan",
            passive_deletes=True,
        )

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    # We store refresh tokens in DB so we can invalidate them
    # (logout, revoke access, suspicious activity)
 
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token      = Column(String(500), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked    = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    user       = relationship("User", back_populates="refresh_tokens")
