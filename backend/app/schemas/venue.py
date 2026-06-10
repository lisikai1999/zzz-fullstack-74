from pydantic import BaseModel


class VenueCreate(BaseModel):
    name: str
    city: str
    max_matches_per_day: int = 2


class VenueOut(BaseModel):
    id: int
    name: str
    city: str
    max_matches_per_day: int

    model_config = {"from_attributes": True}
