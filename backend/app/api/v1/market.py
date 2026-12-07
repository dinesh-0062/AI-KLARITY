from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.resume import MarketInsight
from app.services.market_service import get_market_insight

router = APIRouter(prefix="/market", tags=["market"])


@router.get("", response_model=MarketInsight)
def market_insight(
    role: str = Query(..., min_length=2, max_length=160),
    region: str = Query("Global", min_length=2, max_length=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return get_market_insight(db, role, region)
