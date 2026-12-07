from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.security import verify_token, get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/sync", response_model=UserOut)
def sync_user(decoded: dict = Depends(verify_token), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.firebase_uid == decoded["uid"]).first()
    if not user:
        user = User(firebase_uid=decoded["uid"], email=decoded.get("email"), name=decoded.get("name"))
        db.add(user)
        db.commit()
        db.refresh(user)
    return user

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user