from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
import pytz

from ..database import get_db
from ..models.trip import Trip, ScheduleItem
from ..schemas.trip import TripCreate, TripResponse, ScheduleItemResponse
from ..services.circadian import CircadianEngine
from ..services.flight_api import FlightAPIService

router = APIRouter(prefix="/trips", tags=["trips"])

circadian_engine = CircadianEngine()
flight_service = FlightAPIService()


@router.post("/", response_model=TripResponse)
async def create_trip(trip_data: TripCreate, db: Session = Depends(get_db)):
    """Create a new trip and generate jet lag mitigation schedule."""
    # Calculate timezone difference
    origin_offset = flight_service.get_timezone_offset(trip_data.origin_timezone)
    dest_offset = flight_service.get_timezone_offset(trip_data.destination_timezone)
    tz_diff = dest_offset - origin_offset
    direction = "eastward" if tz_diff > 0 else "westward"

    # Create trip
    trip = Trip(
        flight_number=trip_data.flight_number,
        origin_city=trip_data.origin_city,
        origin_timezone=trip_data.origin_timezone,
        destination_city=trip_data.destination_city,
        destination_timezone=trip_data.destination_timezone,
        departure_time=trip_data.departure_time,
        arrival_time=trip_data.arrival_time,
        timezone_diff_hours=tz_diff,
        direction=direction,
        created_at=datetime.now(pytz.UTC),
    )
    db.add(trip)
    db.flush()  # Get the trip ID

    # Generate schedule
    schedule_items, _, _ = circadian_engine.calculate_schedule(
        trip_data.origin_timezone,
        trip_data.destination_timezone,
        trip_data.departure_time,
        trip_data.arrival_time,
    )

    # Create schedule items
    for item in schedule_items:
        schedule_item = ScheduleItem(
            trip_id=trip.id,
            item_type=item["item_type"],
            phase=item["phase"],
            start_time=item["start_time"],
            end_time=item["end_time"],
            title=item["title"],
            description=item["description"],
        )
        db.add(schedule_item)

    db.commit()
    db.refresh(trip)

    return trip


@router.get("/", response_model=List[TripResponse])
async def get_trips(db: Session = Depends(get_db)):
    """Get all trips."""
    trips = db.query(Trip).order_by(Trip.departure_time.desc()).all()
    return trips


@router.get("/{trip_id}", response_model=TripResponse)
async def get_trip(trip_id: int, db: Session = Depends(get_db)):
    """Get a specific trip by ID."""
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip


@router.delete("/{trip_id}")
async def delete_trip(trip_id: int, db: Session = Depends(get_db)):
    """Delete a trip."""
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    db.delete(trip)
    db.commit()
    return {"message": "Trip deleted successfully"}


@router.patch("/{trip_id}/schedule/{item_id}/complete")
async def mark_schedule_item_complete(
    trip_id: int, item_id: int, db: Session = Depends(get_db)
):
    """Mark a schedule item as completed."""
    item = (
        db.query(ScheduleItem)
        .filter(ScheduleItem.id == item_id, ScheduleItem.trip_id == trip_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Schedule item not found")
    item.completed = 1
    db.commit()
    return {"message": "Item marked as completed"}


@router.get("/{trip_id}/schedule", response_model=List[ScheduleItemResponse])
async def get_trip_schedule(trip_id: int, db: Session = Depends(get_db)):
    """Get the schedule for a specific trip."""
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip.schedule_items
