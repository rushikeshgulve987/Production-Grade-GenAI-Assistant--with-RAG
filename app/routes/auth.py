from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from app.models.schemas import RegisterRequest, LoginRequest, TokenResponse, ErrorResponse
from app.services.auth_service import register_user, authenticate_user, create_access_token, decode_token
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger("routes.auth")
router = APIRouter(prefix="/api/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(req: RegisterRequest):
    success = register_user(req.username, req.password, req.email)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "Username already exists"}
        )
    return {"message": "User registered successfully.", "username": req.username}


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    if not authenticate_user(req.username, req.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Invalid username or password"},
        )
    token = create_access_token(req.username)
    return TokenResponse(
        access_token=token,
        expires_in=settings.jwt_expire_minutes * 60,
    )


def get_current_user(token: str = Depends(oauth2_scheme)) -> str | None:
    """Optional auth dependency – returns username or None (guest)."""
    if not token:
        return None
    return decode_token(token)
