from pydantic import BaseModel
from datetime import date
from app.schemas.team import TeamOut


class KnockoutMatchOut(BaseModel):
    id: int
    season_id: int
    stage: str
    match_number: int
    leg: int
    home_team_id: int | None
    away_team_id: int | None
    home_score: int | None
    away_score: int | None
    match_date: date | None
    winner_team_id: int | None
    home_team: TeamOut | None = None
    away_team: TeamOut | None = None

    model_config = {"from_attributes": True}


class KnockoutScoreUpdate(BaseModel):
    home_score: int
    away_score: int
