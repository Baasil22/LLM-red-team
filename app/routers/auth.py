"""
Authentication Router
JWT-based multi-user authentication
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
import uuid
import json
from pathlib import Path

from config import settings

router = APIRouter()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token", auto_error=False)

# User storage (SQLite in production, JSON for simplicity here)
USERS_FILE = Path("data/users.json")
USERS_FILE.parent.mkdir(parents=True, exist_ok=True)


# ============ Pydantic Models ============

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    role: str = "user"  # user, admin, analyst


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: Optional[str]
    role: str
    created_at: str
    is_active: bool


class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: UserResponse


class TokenData(BaseModel):
    username: Optional[str] = None
    user_id: Optional[str] = None


class APIKeyCreate(BaseModel):
    name: str
    expires_days: Optional[int] = 365


class APIKeyResponse(BaseModel):
    id: str
    name: str
    key_prefix: str
    created_at: str
    expires_at: str
    is_active: bool


# ============ User Storage Helpers ============

def load_users() -> dict:
    """Load users from JSON file"""
    if USERS_FILE.exists():
        return json.loads(USERS_FILE.read_text())
    return {"users": {}, "api_keys": {}}


def save_users(data: dict):
    """Save users to JSON file"""
    USERS_FILE.write_text(json.dumps(data, indent=2))


def get_user_by_username(username: str) -> Optional[dict]:
    """Get user by username"""
    data = load_users()
    for user_id, user in data["users"].items():
        if user["username"] == username:
            user["id"] = user_id
            return user
    return None


def get_user_by_id(user_id: str) -> Optional[dict]:
    """Get user by ID"""
    data = load_users()
    user = data["users"].get(user_id)
    if user:
        user["id"] = user_id
    return user


# ============ Password & Token Helpers ============

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(hours=24))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")


def decode_token(token: str) -> Optional[TokenData]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        username = payload.get("sub")
        user_id = payload.get("user_id")
        if username is None:
            return None
        return TokenData(username=username, user_id=user_id)
    except JWTError:
        return None


# ============ Dependency Injection ============

async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    """Get current authenticated user from JWT token"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if not token:
        raise credentials_exception
    
    token_data = decode_token(token)
    if token_data is None or token_data.user_id is None:
        raise credentials_exception
    
    user = get_user_by_id(token_data.user_id)
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_user_optional(token: str = Depends(oauth2_scheme)) -> Optional[dict]:
    """Get current user if authenticated, else None"""
    if not token:
        return None
    
    token_data = decode_token(token)
    if token_data is None or token_data.user_id is None:
        return None
    
    return get_user_by_id(token_data.user_id)


def require_role(allowed_roles: list):
    """Dependency to require specific roles"""
    async def role_checker(user: dict = Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return user
    return role_checker


# ============ API Endpoints ============

@router.post("/register", response_model=UserResponse)
async def register_user(user_data: UserCreate):
    """Register a new user"""
    # Check if username exists
    if get_user_by_username(user_data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Create user
    user_id = str(uuid.uuid4())
    user = {
        "username": user_data.username,
        "email": user_data.email,
        "full_name": user_data.full_name,
        "hashed_password": get_password_hash(user_data.password),
        "role": user_data.role,
        "created_at": datetime.utcnow().isoformat(),
        "is_active": True
    }
    
    # Save user
    data = load_users()
    data["users"][user_id] = user
    save_users(data)
    
    return UserResponse(
        id=user_id,
        username=user["username"],
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        created_at=user["created_at"],
        is_active=user["is_active"]
    )


@router.post("/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login and get access token"""
    user = get_user_by_username(form_data.username)
    
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is disabled"
        )
    
    # Create access token
    access_token = create_access_token(
        data={"sub": user["username"], "user_id": user["id"]},
        expires_delta=timedelta(hours=24)
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=86400,
        user=UserResponse(
            id=user["id"],
            username=user["username"],
            email=user["email"],
            full_name=user.get("full_name"),
            role=user["role"],
            created_at=user["created_at"],
            is_active=user.get("is_active", True)
        )
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return UserResponse(
        id=current_user["id"],
        username=current_user["username"],
        email=current_user["email"],
        full_name=current_user.get("full_name"),
        role=current_user["role"],
        created_at=current_user["created_at"],
        is_active=current_user.get("is_active", True)
    )


@router.post("/api-keys", response_model=APIKeyResponse)
async def create_api_key(
    key_data: APIKeyCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new API key for programmatic access"""
    key_id = str(uuid.uuid4())
    api_key = f"rt_{uuid.uuid4().hex}"  # rt_ prefix for "red team"
    
    expires_at = datetime.utcnow() + timedelta(days=key_data.expires_days or 365)
    
    key_record = {
        "name": key_data.name,
        "key_hash": get_password_hash(api_key),
        "key_prefix": api_key[:12],
        "user_id": current_user["id"],
        "created_at": datetime.utcnow().isoformat(),
        "expires_at": expires_at.isoformat(),
        "is_active": True
    }
    
    # Save API key
    data = load_users()
    if "api_keys" not in data:
        data["api_keys"] = {}
    data["api_keys"][key_id] = key_record
    save_users(data)
    
    # Return the key only once - user must save it
    return {
        "id": key_id,
        "name": key_record["name"],
        "key_prefix": key_record["key_prefix"],
        "key": api_key,  # Only returned on creation
        "created_at": key_record["created_at"],
        "expires_at": key_record["expires_at"],
        "is_active": key_record["is_active"]
    }


@router.get("/api-keys")
async def list_api_keys(current_user: dict = Depends(get_current_user)):
    """List all API keys for current user"""
    data = load_users()
    user_keys = []
    
    for key_id, key in data.get("api_keys", {}).items():
        if key["user_id"] == current_user["id"]:
            user_keys.append(APIKeyResponse(
                id=key_id,
                name=key["name"],
                key_prefix=key["key_prefix"],
                created_at=key["created_at"],
                expires_at=key["expires_at"],
                is_active=key["is_active"]
            ))
    
    return {"api_keys": user_keys}


@router.delete("/api-keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Revoke an API key"""
    data = load_users()
    
    if key_id not in data.get("api_keys", {}):
        raise HTTPException(status_code=404, detail="API key not found")
    
    if data["api_keys"][key_id]["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not your API key")
    
    data["api_keys"][key_id]["is_active"] = False
    save_users(data)
    
    return {"message": "API key revoked"}
