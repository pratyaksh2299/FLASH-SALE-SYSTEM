"""
  JWT = JSON Web Token. It is a signed string that proves
  who you are without hitting the database every request.
 
  Structure: header.payload.signature
  Example:   eyJhbGc.eyJ1c2VyX2lk.SflKxwRJ
 
  Payload (decoded) contains:
    {
      "user_id": 42,
      "username": "john",
      "role": "user",
      "exp": 1716239022   ← expiry timestamp
    }
 
  The server signs it with SECRET_KEY. Nobody can fake it
  without knowing the secret. When a request arrives, we
  just verify the signature — no DB lookup needed.
 
  TWO TOKEN TYPES:
  Access token:  Short-lived (30 mins). Used for every API call.
  Refresh token: Long-lived (7 days). Only used to get new access token.
  This way: if access token is stolen, it expires in 30 mins.
"""

from jose import JWTError,jwt
from datetime import datetime,timedelta,timezone
from typing import Optional
import os
from dotenv import load_dotenv
load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN    EXPIRE_DAYS", 7))

def create_access_token(user_id:int,username:str,role:str) ->str:
    """
    Creates a short-lived access token (30 minutes).
    Include this in every API request as: Authorization: Bearer <token>
 
    What goes inside:
      sub       → subject (user_id as string — JWT convention)
      username  → user's username
      role      → "user" or "admin"
      type      → "access" (so we can reject refresh tokens used as access)
      exp       → expiry time (auto-checked by jose library)
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "username" : username,
        "role": role,
        "exp": expire,
        "iat" : datetime.now(timezone.utc),
        "type": "access"
    }
    return jwt.encode(payload,SECRET_KEY,algorithm=ALGORITHM)


def create_refresh_token(user_id:int) -> str:
    """
    Long-lived token (7 days).
    Store securely. Use ONLY to get new access tokens.
    Never use for API calls — only for /auth/refresh.
 
    Minimal payload — just user_id and type.
    """
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat" : datetime.now(timezone.utc),
        "type": "refresh"
    }
    return jwt.encode(payload,SECRET_KEY,algorithm=ALGORITHM) 

def decode_token(token:str) -> Optional[dict]:
    """
    Decodes and verifies the JWT token.
    Returns the payload if valid, or None if invalid/expired.
    """
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None
    
def get_user_id_from_token(token:str) -> Optional[int]:
    payload = decode_token(token)
    if payload and "sub" in payload:
        return int(payload["sub"])

