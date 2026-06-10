from pydantic import BaseModel
from app.schemas.team import TeamOut


class StandingOut(BaseModel):
    team_id: int
    team: TeamOut | None = None
    played: int
    won: int
    drawn: int
    lost: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int
    position: int

    model_config = {"from_attributes": True}
