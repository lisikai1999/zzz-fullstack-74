from sqlalchemy import Column, Integer, String, Date, Text
from app.database import Base


class Season(Base):
    __tablename__ = "seasons"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    win_points = Column(Integer, default=3)
    draw_points = Column(Integer, default=1)
    loss_points = Column(Integer, default=0)
    tiebreaker_order = Column(String, default="goal_difference,head_to_head,away_goals")
    rest_days = Column(Text, default="[]")
    max_matches_per_round = Column(Integer, default=4)
    status = Column(String, default="draft")
