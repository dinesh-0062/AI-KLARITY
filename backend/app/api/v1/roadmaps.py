from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.roadmap import RoadmapCreate, RoadmapDayUpdate, RoadmapOut, TodayOut
from app.services.roadmap_service import (
    generate_roadmap, get_roadmap, get_today, list_roadmaps, rebalance_roadmap, update_day,
)

router = APIRouter(prefix="/roadmaps", tags=["roadmaps"])


@router.post("", response_model=RoadmapOut, status_code=201)
def create_roadmap(request: RoadmapCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return generate_roadmap(db, user.id, request)


@router.get("", response_model=list[RoadmapOut])
def get_roadmaps(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list_roadmaps(db, user.id)


@router.get("/today", response_model=TodayOut)
def today(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return get_today(db, user.id)


@router.get("/{roadmap_id}", response_model=RoadmapOut)
def roadmap_detail(roadmap_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return get_roadmap(db, user.id, roadmap_id)


@router.post("/{roadmap_id}/rebalance", response_model=RoadmapOut)
def rebalance(roadmap_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return rebalance_roadmap(db, user.id, roadmap_id)


@router.patch("/{roadmap_id}/days/{day_number}", response_model=RoadmapOut)
def set_day(
    roadmap_id: int,
    day_number: int,
    update: RoadmapDayUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if day_number < 1:
        raise HTTPException(422, "Day number must be positive.")
    return update_day(db, user.id, roadmap_id, day_number, update.completed)
