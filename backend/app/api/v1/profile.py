from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import ProfileUpdate, UserOut

router = APIRouter(prefix="/profile", tags=["profile"])


@router.put("", response_model=UserOut)
def update_profile(request: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.field = request.field.strip()
    user.target_role = request.target_role.strip()
    user.experience_level = request.experience_level.strip()
    user.preferred_language = request.preferred_language.strip()
    user.daily_study_minutes = request.daily_study_minutes
    user.onboarding_completed = request.onboarding_completed
    db.commit()
    db.refresh(user)
    return user
