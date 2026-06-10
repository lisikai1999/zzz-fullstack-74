from pydantic import BaseModel
from datetime import date


class SeasonCreate(BaseModel):
    name: str
    start_date: date
    end_date: date
    win_points: int = 3
    draw_points: int = 1
    loss_points: int = 0
    tiebreaker_order: str = "goal_difference,head_to_head,away_goals"
    rest_days: list[str] = []
    max_matches_per_round: int = 4


class SeasonOut(BaseModel):
    id: int
    name: str
    start_date: date
    end_date: date
    win_points: int
    draw_points: int
    loss_points: int
    tiebreaker_order: str
    rest_days: str
    max_matches_per_round: int
    status: str

    model_config = {"from_attributes": True}
