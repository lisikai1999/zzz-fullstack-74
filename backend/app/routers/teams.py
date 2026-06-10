from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models.team import Team
from app.schemas.team import TeamCreate, TeamOut

router = APIRouter(prefix="/api/teams", tags=["teams"])


@router.get("", response_model=list[TeamOut])
def list_teams(db: Session = Depends(get_db)):
    return db.query(Team).options(joinedload(Team.venue)).all()


@router.post("", response_model=TeamOut, status_code=201)
def create_team(data: TeamCreate, db: Session = Depends(get_db)):
    team = Team(**data.model_dump())
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("/{team_id}", response_model=TeamOut)
def get_team(team_id: int, db: Session = Depends(get_db)):
    team = db.query(Team).options(joinedload(Team.venue)).get(team_id)
    if not team:
        raise HTTPException(404, "Team not found")
    return team


@router.put("/{team_id}", response_model=TeamOut)
def update_team(team_id: int, data: TeamCreate, db: Session = Depends(get_db)):
    team = db.query(Team).get(team_id)
    if not team:
        raise HTTPException(404, "Team not found")
    for k, v in data.model_dump().items():
        setattr(team, k, v)
    db.commit()
    db.refresh(team)
    return team
