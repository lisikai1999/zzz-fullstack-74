from pydantic import BaseModel
from datetime import date
from app.schemas.team import TeamOut


class MatchOut(BaseModel):
    id: int
    season_id: int
    round: int
    match_date: date | None
    home_team_id: int
    away_team_id: int
    venue_id: int
    home_score: int | None
    away_score: int | None
    status: str
    leg: int
    home_team: TeamOut | None = None
    away_team: TeamOut | None = None

    model_config = {"from_attributes": True}


class ScoreUpdate(BaseModel):
    home_score: int
    away_score: int


class MatchMoveRequest(BaseModel):
    match_id: int
    new_round: int | None = None
    new_date: date | None = None
