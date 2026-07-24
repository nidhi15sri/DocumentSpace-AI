from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import create_access_token
from backend.app.schemas.auth import UserCreate, UserResponse, Token
from backend.app.services.auth_service import AuthService, get_current_user
from backend.app.models.user import User, UserRole

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """Registers a new user account. Role defaults to Employee."""
    return AuthService.create_user(db, user_in)

@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Authenticates credentials and issues a JWT access token."""
    user = AuthService.authenticate_user(db, form_data.username, form_data.password)
    access_token = create_access_token(subject=user.email, role=user.role.value)
    
    # Audit log login action
    from backend.app.models.audit import AuditLog
    log = AuditLog(
        user_id=user.id,
        action="LOGIN",
        details=f"User logged in from API",
        ip_address=None
    )
    db.add(log)
    db.commit()

    return Token(
        access_token=access_token,
        token_type="bearer",
        role=user.role,
        email=user.email
    )

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns profile details of the currently authenticated user."""
    return current_user
