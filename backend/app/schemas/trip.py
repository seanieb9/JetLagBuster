from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from ..models.trip import ScheduleItemType, TripPhase


class FlightSearchRequest(BaseModel):
    flight_number: Optional[str] = None
    origin_city: Optional[str] = None
    destination_city: Optional[str] = None
    date: Optional[str] = None  # YYYY-MM-DD format


class FlightSearchResponse(BaseModel):
    flight_number: str
    airline: str
    origin_city: str
    origin_airport: str
    origin_timezone: str
    destination_city: str
    destination_airport: str
    destination_timezone: str
    departure_time: datetime
    arrival_time: datetime
    status: Optional[str] = None


class TripCreate(BaseModel):
    flight_number: Optional[str] = None
    origin_city: str
    origin_timezone: str
    destination_city: str
    destination_timezone: str
    departure_time: datetime
    arrival_time: datetime


class ScheduleItemResponse(BaseModel):
    id: int
    item_type: ScheduleItemType
    phase: TripPhase
    start_time: datetime
    end_time: Optional[datetime]
    title: str
    description: Optional[str]
    completed: bool

    class Config:
        from_attributes = True


class TripResponse(BaseModel):
    id: int
    flight_number: Optional[str]
    origin_city: str
    origin_timezone: str
    destination_city: str
    destination_timezone: str
    departure_time: datetime
    arrival_time: datetime
    timezone_diff_hours: float
    direction: str
    created_at: datetime
    schedule_items: List[ScheduleItemResponse]

    class Config:
        from_attributes = True
