from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from datetime import date
from app.database import get_db
from app.models.match import Match
from app.schemas.match import MatchOut, ScoreUpdate
from app.services.scheduler import generate_season_schedule
from app.services.standings import compute_standings
from pydantic import BaseModel

router = APIRouter(prefix="/api/seasons/{season_id}", tags=["schedule"])


class GenerateRequest(BaseModel):
    team_ids: list[int]


@router.post("/generate", response_model=list[MatchOut])
def generate_schedule(season_id: int, req: GenerateRequest, db: Session = Depends(get_db)):
    try:
        matches = generate_season_schedule(db, season_id, req.team_ids)
        db.refresh(matches[0]) if matches else None
        return db.query(Match).options(
            joinedload(Match.home_team), joinedload(Match.away_team)
        ).filter(Match.season_id == season_id).all()
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/schedule", response_model=list[MatchOut])
def get_schedule(
    season_id: int,
    round: int | None = Query(None),
    match_date: date | None = Query(None, alias="date"),
    db: Session = Depends(get_db),
):
    q = db.query(Match).options(
        joinedload(Match.home_team), joinedload(Match.away_team)
    ).filter(Match.season_id == season_id)

    if round is not None:
        q = q.filter(Match.round == round)
    if match_date is not None:
        q = q.filter(Match.match_date == match_date)

    return q.order_by(Match.round, Match.id).all()


@router.put("/matches/{match_id}/score", response_model=MatchOut)
def update_score(season_id: int, match_id: int, data: ScoreUpdate, db: Session = Depends(get_db)):
    match = db.query(Match).filter(Match.id == match_id, Match.season_id == season_id).first()
    if not match:
        raise HTTPException(404, "Match not found")

    match.home_score = data.home_score
    match.away_score = data.away_score
    match.status = "played"
    db.commit()

    # Recompute standings
    compute_standings(db, season_id)

    db.refresh(match)
    return match
