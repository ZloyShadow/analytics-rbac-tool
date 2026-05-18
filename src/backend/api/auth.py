"""
Authentication API endpoints.
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from ..app.database import get_db
from ..app.security import authenticate_user, create_access_token, verify_token
from ..app.config import settings
from ..schemas.auth import Token, LoginRequest, LoginResponse, LogoutResponse, UserResponse
from ..schemas.common import SuccessResponse

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


@router.post("/login", response_model=SuccessResponse[LoginResponse])
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return JWT token.
    """
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "user_id": user.id},
        expires_delta=access_token_expires
    )
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.commit()
    
    return SuccessResponse(
        data=LoginResponse(
            data=Token(access_token=access_token, token_type="bearer"),
            message="Login successful"
        )
    )


@router.post("/logout", response_model=SuccessResponse[LogoutResponse])
async def logout(token: str = Depends(oauth2_scheme)):
    """
    Logout user (invalidate token on client side).
    """
    # Note: JWT tokens are stateless, so we just return success
    # In production, you might want to implement a token blacklist
    return SuccessResponse(
        data=LogoutResponse(message="Successfully logged out")
    )


@router.get("/me", response_model=SuccessResponse[UserResponse])
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """
    Get current user information.
    """
    token_data = verify_token(token)
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.id == token_data.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return SuccessResponse(data=UserResponse.from_orm(user))


# Import datetime for last_login update
from datetime import datetime
from ..models.user import User