from fastapi import Depends,HTTPException,status,Request
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from dotenv import load_dotenv
import os
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")

# This tells FastAPI where the login endpoint is
# Used for Swagger UI "Authorize" button
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="http://localhost:8004/auth/login"
)

class CurrentUser:
    def __init__(self,user_id:int,username:str,role:str):
        self.user_id = user_id
        self.username = username
        self.role = role

    @property
    def is_admin(self) ->bool:
        return self.role == "admin"
    
async def get_current_user(token:str =Depends(oauth2_scheme)):
    """
    Dependency to get current user from access token.
    Use in any endpoint that needs auth: current_user: CurrentUser = Depends(get_current_user)
    """
    credientials_exception =HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail = "Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    try:
        payload = jwt.decode(token,SECRET_KEY,algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            raise credientials_exception
        user_id :str = payload.get("sub")
        username :str = payload.get("username")
        role :str = payload.get("role")
        if user_id is None or username is None or role is None:
            raise credientials_exception
        
        return CurrentUser(user_id=int(user_id),username=username,role=role)

    except JWTError:
        raise credientials_exception


async def admin_required(current_user:CurrentUser = Depends(get_current_user)):
    """
    Dependency to ensure the current user is an admin.
    Use in any endpoint that requires admin: Depends(admin_required)
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user