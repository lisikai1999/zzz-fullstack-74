import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.season import Season
from app.schemas.season import SeasonCreate, SeasonOut

router = APIRouter(prefix="/api/seasons", tags=["seasons"])


@router.get("", response_model=list[SeasonOut])
def list_seasons(db: Session = Depends(get_db)):
    return db.query(Season).all()


@router.post("", response_model=SeasonOut, status_code=201)
def create_season(data: SeasonCreate, db: Session = Depends(get_db)):
    season = Season(
        name=data.name,
        start_date=data.start_date,
        end_date=data.end_date,
        win_points=data.win_points,
        draw_points=data.draw_points,
        loss_points=data.loss_points,
        tiebreaker_order=data.tiebreaker_order,
        rest_days=json.dumps(data.rest_days),
        max_matches_per_round=data.max_matches_per_round,
    )
    db.add(season)
    db.commit()
    db.refresh(season)
    return season


@router.get("/{season_id}", response_model=SeasonOut)
def get_season(season_id: int, db: Session = Depends(get_db)):
    season = db.query(Season).get(season_id)
    if not season:
        raise HTTPException(404, "Season not found")
    return season
