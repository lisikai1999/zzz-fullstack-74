from pydantic import BaseModel
from app.schemas.venue import VenueOut


class TeamCreate(BaseModel):
    name: str
    city: str
    venue_id: int


class TeamOut(BaseModel):
    id: int
    name: str
    city: str
    venue_id: int
    venue: VenueOut | None = None

    model_config = {"from_attributes": True}
