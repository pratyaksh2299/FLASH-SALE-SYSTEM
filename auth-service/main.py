from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from jose import JWTError
import re, sys, os

from shared.auth_middleware import get_current_user

sys.path.append("../shared")

from shared.database import get_db, get_read_db, engine, Base, AsyncSessionLocal
from models import User, RefreshToken
from password_handler import hash_password, verify_password
from jwt_handler import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    create_refresh_token,
    decode_token,
    REFRESH_TOKEN_EXPIRE_DAYS
)

from dotenv import load_dotenv
load_dotenv()


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")  # Used for Swagger UI "Authorize" button


def utc_now() -> datetime:
    return datetime.utcnow()

# ================================================================
# PYDANTIC SCHEMAS
# ================================================================
 
class RegisterRequest(BaseModel):
    email:    str
    username: str
    password: str
 
    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Must contain at least one uppercase letter")
        if not re.search(r"[0-9]", v):
            raise ValueError("Must contain at least one number")
        return v
 
    @field_validator("username")
    @classmethod
    def username_length(cls, v):
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        if not re.match(r"^[a-zA-Z0-9_]+$", v):
            raise ValueError("Only letters, numbers, underscore allowed")
        return v.lower()
    

class RegisterResponse(BaseModel):
    id:      int
    email:   str
    username: str
    role:    str
    message: str


class TokenResponse(BaseModel):
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    expires_in:    int  # seconds until access token expires

class RefreshRequest(BaseModel):
    refresh_token: str

class UserProfile(BaseModel):
    id:         int
    email:      str
    username:   str
    role:       str
    is_active:  bool
    created_at: datetime
 
    class Config:
        from_attributes = True


# ================================================================
# FASTAPI APP
@asynccontextmanager 
async def lifespan(app: FastAPI):    # Create tables on startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await create_default_admin()  # Create default admin user
    print("Auth service started.")
    yield

app =FastAPI(title="Auth Service", version="1.0", lifespan=lifespan)


async def create_default_admin():
    """Create a default admin user if none exist. Called on startup."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.role == "admin"))
        if not result.scalars().first():
            admin_user = User(
                email="admin@flashsale.com",
                username="admin",
                hashed_password=hash_password("Admin@123"),  # Strong default password (change in production!)
                role="admin"
            )
            db.add(admin_user)
            await db.commit()
            print("Default admin user created:")

# ================================================================
# API 1: REGISTER
# URL:    POST /auth/register

@app.post("/auth/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check if email or username already exists
    existing_user = await db.execute(
       select(User).where((User.email == request.email) | (User.username == request.username))
    )
    if existing_user.scalars().first():
        raise HTTPException(status_code=400, detail="Email or username already registered")
    
    new_user = User(
        email=request.email,
        username=request.username,
        hashed_password=hash_password(request.password),
        role="user"
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user) # Get the new user's ID after commit

    return RegisterResponse(
        id=new_user.id,
        email=new_user.email,
        username=new_user.username,
        role=new_user.role,
        message="User registered successfully"
    )

# login and token generation
@app.post("/auth/login", response_model=TokenResponse)
async def login(form_data: OAuth2PasswordRequestForm =Depends(),db: AsyncSession = Depends(get_db)):

    result =await db.execute(
        select(User).where(User.username == form_data.username)
    ) 

    user = result.scalars().one_or_none()
    if not user or not user.is_active or not verify_password(form_data.password,user.hashed_password):
        raise HTTPException(status_code=400,detail="Incorrect username or password")
    
    access_token = create_access_token(user_id=user.id,username=user.username,role=user.role)
    refresh_token = create_refresh_token(user_id=user.id)
    
    # Store refresh token in DB (one per user)
    refresh_token_result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked == False,
        )
    )
    refresh_token_entry = refresh_token_result.scalars().first()
    expires_at = utc_now() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    if refresh_token_entry:
        refresh_token_entry.token = refresh_token
        refresh_token_entry.expires_at = expires_at
    else:
        db.add(
            RefreshToken(
                user_id=user.id,
                token=refresh_token,
                expires_at=expires_at
            )
        )
    
    # update last login time
    await db.execute(
        update(User).where(User.id == user.id).values(last_login=utc_now())
    )

    await db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


# ================================================================
# refresh token endpoint
@app.post("/auth/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshRequest, db: AsyncSession = Depends(get_db)):

    # 1. Verify refresh token signature and extract user_id
    try:
        payload = decode_token(request.refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        
        user_id = int(payload.get("sub"))
        # 2. Check if refresh token exists in DB and is valid (not revoked, not expired)
        refresh_token_entry = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.token == request.refresh_token,
                RefreshToken.revoked == False,
            )
        )
        refresh_token_entry = refresh_token_entry.scalars().one_or_none()
        expires_at = refresh_token_entry.expires_at if refresh_token_entry else None
        if not refresh_token_entry or expires_at < utc_now():
            raise HTTPException(status_code=401,detail="Refresh token expired or revoked")
        
        # 3. Get user info for new access token
        user_result =await db.execute(select(User).where(User.id == user_id))
        user = user_result.scalars().one_or_none()
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Issue new pair
        new_access  = create_access_token(user.id, user.username, user.role)
        new_refresh = create_refresh_token(user.id)
        refresh_token_entry.revoked = True

        db.add(
            RefreshToken(
                user_id =user_id,
                token = new_refresh,
                expires_at = utc_now() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
            )
        )
        await db.commit()

        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


@app.post("/auth/logout")
async def logout(
    request: RefreshRequest,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    # Revoke refresh token in DB
    # Access token expires naturally in ≤30 mins — cannot be invalidated
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.token == request.refresh_token)
        .values(revoked=True)
    )
    await db.commit()
    return {"message": "Logged out successfully"}

# ================================================================
# API 5: GET MY PROFILE
# URL:    GET /auth/me
# Header: Authorization: Bearer <access_token>
# Auth:   required
# ================================================================

@app.get("/auth/me", response_model=UserProfile)
async def get_my_profile(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(User.id == current_user.user_id)
    )
    user = result.scalars().one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    return user
