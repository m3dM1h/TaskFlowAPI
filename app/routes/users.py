"""Endpoints utilisateur : inscription, connexion, profil."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import schemas
from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import User

router = APIRouter(tags=["users"])


class LoginData(BaseModel):
    username: str
    password: str


@router.post("/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def register(data: schemas.UserCreate, db: Session = Depends(get_db)):
    exists = db.query(User).filter((User.username == data.username) | (User.email == data.email)).first()
    if exists:
        raise HTTPException(status_code=400, detail="Username or email already registered")
    user = User(username=data.username, email=data.email, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=schemas.Token)
def login(data: LoginData, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    # Même message d'erreur si l'utilisateur n'existe pas ou si le mot de passe est faux
    if user is None or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    return schemas.Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=schemas.UserOut)
def profile(current_user: User = Depends(get_current_user)):
    """Profil de l'utilisateur authentifié."""
    return current_user
