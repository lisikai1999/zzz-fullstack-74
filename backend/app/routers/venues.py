from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.venue import Venue
from app.schemas.venue import VenueCreate, VenueOut

router = APIRouter(prefix="/api/venues", tags=["venues"])


@router.get("", response_model=list[VenueOut])
def list_venues(db: Session = Depends(get_db)):
    return db.query(Venue).all()


@router.post("", response_model=VenueOut, status_code=201)
def create_venue(data: VenueCreate, db: Session = Depends(get_db)):
    venue = Venue(**data.model_dump())
    db.add(venue)
    db.commit()
    db.refresh(venue)
    return venue


@router.get("/{venue_id}", response_model=VenueOut)
def get_venue(venue_id: int, db: Session = Depends(get_db)):
    venue = db.query(Venue).get(venue_id)
    if not venue:
        raise HTTPException(404, "Venue not found")
    return venue
