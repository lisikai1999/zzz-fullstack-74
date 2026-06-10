from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models.standing import Standing
from app.schemas.standing import StandingOut
from app.services.standings import compute_standings

router = APIRouter(prefix="/api/seasons/{season_id}/standings", tags=["standings"])


@router.get("", response_model=list[StandingOut])
def get_standings(season_id: int, db: Session = Depends(get_db)):
    # Recompute to ensure freshness
    compute_standings(db, season_id)
    return db.query(Standing).options(
        joinedload(Standing.team)
    ).filter(
        Standing.season_id == season_id
    ).order_by(Standing.position).all()
