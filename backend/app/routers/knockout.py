from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models.knockout import KnockoutMatch
from app.schemas.knockout import KnockoutMatchOut, KnockoutScoreUpdate
from app.services.knockout import generate_knockout_bracket, resolve_knockout_tie

router = APIRouter(prefix="/api/seasons/{season_id}/knockout", tags=["knockout"])


@router.post("/generate", response_model=list[KnockoutMatchOut])
def generate_bracket(season_id: int, db: Session = Depends(get_db)):
    try:
        bracket = generate_knockout_bracket(db, season_id)
        return db.query(KnockoutMatch).options(
            joinedload(KnockoutMatch.home_team),
            joinedload(KnockoutMatch.away_team),
        ).filter(KnockoutMatch.season_id == season_id).all()
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("", response_model=list[KnockoutMatchOut])
def get_bracket(season_id: int, db: Session = Depends(get_db)):
    return db.query(KnockoutMatch).options(
        joinedload(KnockoutMatch.home_team),
        joinedload(KnockoutMatch.away_team),
    ).filter(
        KnockoutMatch.season_id == season_id
    ).order_by(KnockoutMatch.stage, KnockoutMatch.match_number, KnockoutMatch.leg).all()


@router.put("/matches/{match_id}/score", response_model=KnockoutMatchOut)
def update_knockout_score(season_id: int, match_id: int, data: KnockoutScoreUpdate, db: Session = Depends(get_db)):
    match = db.query(KnockoutMatch).filter(
        KnockoutMatch.id == match_id,
        KnockoutMatch.season_id == season_id,
    ).first()
    if not match:
        raise HTTPException(404, "Knockout match not found")

    match.home_score = data.home_score
    match.away_score = data.away_score
    db.commit()

    # Try to resolve the tie
    resolve_knockout_tie(db, season_id, match.stage, match.match_number)

    db.refresh(match)
    return match


@router.get("/tree")
def get_bracket_tree(season_id: int, db: Session = Depends(get_db)):
    """Return bracket in tree structure for visualization."""
    matches = db.query(KnockoutMatch).options(
        joinedload(KnockoutMatch.home_team),
        joinedload(KnockoutMatch.away_team),
    ).filter(KnockoutMatch.season_id == season_id).all()

    tree = {"QF": [], "SF": [], "F": []}
    for m in matches:
        entry = {
            "id": m.id,
            "match_number": m.match_number,
            "leg": m.leg,
            "home_team": {"id": m.home_team.id, "name": m.home_team.name} if m.home_team else None,
            "away_team": {"id": m.away_team.id, "name": m.away_team.name} if m.away_team else None,
            "home_score": m.home_score,
            "away_score": m.away_score,
            "winner_team_id": m.winner_team_id,
        }
        tree[m.stage].append(entry)

    return tree
