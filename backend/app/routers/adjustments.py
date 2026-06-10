import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.match import Match
from app.models.season import Season
from app.models.team import Team
from app.schemas.match import MatchMoveRequest
from app.services.constraints import ConstraintEngine, MatchSlot, Violation
from app.services.fairness import compute_fairness

router = APIRouter(prefix="/api/seasons/{season_id}", tags=["adjustments"])


@router.post("/validate-move")
def validate_move(season_id: int, req: MatchMoveRequest, db: Session = Depends(get_db)):
    """Validate whether moving a match violates constraints."""
    season = db.query(Season).get(season_id)
    if not season:
        raise HTTPException(404, "Season not found")

    match = db.query(Match).filter(Match.id == req.match_id, Match.season_id == season_id).first()
    if not match:
        raise HTTPException(404, "Match not found")

    # Build current schedule as MatchSlots
    all_matches = db.query(Match).filter(Match.season_id == season_id).all()
    slots = []
    target_idx = -1
    for i, m in enumerate(all_matches):
        if m.id == req.match_id:
            target_idx = i
            new_round = req.new_round if req.new_round else m.round
            slots.append(MatchSlot(new_round, m.home_team_id, m.away_team_id, m.venue_id, m.leg))
        else:
            slots.append(MatchSlot(m.round, m.home_team_id, m.away_team_id, m.venue_id, m.leg))

    teams = db.query(Team).all()
    team_dicts = [{"id": t.id, "city": t.city, "venue_id": t.venue_id} for t in teams]
    rest_days = json.loads(season.rest_days) if season.rest_days else []

    engine = ConstraintEngine(team_dicts, rest_days, season.max_matches_per_round)
    violations = engine.find_violations(slots)

    return {
        "valid": len(violations) == 0,
        "violations": [
            {"constraint": v.constraint, "description": v.description}
            for v in violations
        ],
    }


@router.post("/adjust")
def adjust_match(season_id: int, req: MatchMoveRequest, db: Session = Depends(get_db)):
    """Move a match to a new round/date."""
    match = db.query(Match).filter(Match.id == req.match_id, Match.season_id == season_id).first()
    if not match:
        raise HTTPException(404, "Match not found")

    if req.new_round:
        match.round = req.new_round
    if req.new_date:
        match.match_date = req.new_date

    db.commit()
    db.refresh(match)
    return {"id": match.id, "round": match.round, "match_date": match.match_date.isoformat() if match.match_date else None}


@router.get("/violations")
def get_violations(season_id: int, db: Session = Depends(get_db)):
    """Check all constraint violations for current schedule."""
    season = db.query(Season).get(season_id)
    if not season:
        raise HTTPException(404, "Season not found")

    all_matches = db.query(Match).filter(Match.season_id == season_id).all()
    slots = [MatchSlot(m.round, m.home_team_id, m.away_team_id, m.venue_id, m.leg) for m in all_matches]

    teams = db.query(Team).all()
    team_dicts = [{"id": t.id, "city": t.city, "venue_id": t.venue_id} for t in teams]
    rest_days = json.loads(season.rest_days) if season.rest_days else []

    engine = ConstraintEngine(team_dicts, rest_days, season.max_matches_per_round)
    violations = engine.find_violations(slots)

    return {
        "total": len(violations),
        "violations": [
            {"constraint": v.constraint, "description": v.description, "priority": v.priority}
            for v in violations
        ],
    }


@router.get("/fairness")
def get_fairness(season_id: int, db: Session = Depends(get_db)):
    """Get rest day fairness analysis."""
    return compute_fairness(db, season_id)
