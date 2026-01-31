from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from typing import Optional, List
from datetime import datetime, timedelta
from functools import lru_cache
import os
import httpx
import pytz
import enum

# ============== Config ==============
class Settings(BaseSettings):
    database_url: str = ""
    aviationstack_api_key: str = ""

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

# ============== Database (Supabase) ==============
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, Float, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session

Base = declarative_base()

# Lazy database connection to avoid issues at module load time
_engine = None
_SessionLocal = None

def get_engine():
    global _engine
    if _engine is None:
        database_url = os.environ.get("DATABASE_URL", "")
        if database_url and database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        if database_url:
            _engine = create_engine(database_url)
    return _engine

def get_session_local():
    global _SessionLocal
    if _SessionLocal is None:
        engine = get_engine()
        if engine:
            _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return _SessionLocal

def get_db():
    SessionLocal = get_session_local()
    if not SessionLocal:
        raise HTTPException(status_code=500, detail="Database not configured. Check DATABASE_URL environment variable.")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============== Models ==============
class ScheduleItemType(str, enum.Enum):
    SLEEP = "sleep"
    WAKE = "wake"
    LIGHT_SEEK = "light_seek"
    LIGHT_AVOID = "light_avoid"
    CAFFEINE_OK = "caffeine_ok"
    CAFFEINE_AVOID = "caffeine_avoid"
    MEAL = "meal"
    MELATONIN = "melatonin"

class TripPhase(str, enum.Enum):
    PRE_FLIGHT = "pre_flight"
    IN_FLIGHT = "in_flight"
    POST_FLIGHT = "post_flight"

class Trip(Base):
    __tablename__ = "trips"
    id = Column(Integer, primary_key=True, index=True)
    flight_number = Column(String, nullable=True)
    origin_city = Column(String, nullable=False)
    origin_timezone = Column(String, nullable=False)
    destination_city = Column(String, nullable=False)
    destination_timezone = Column(String, nullable=False)
    departure_time = Column(DateTime(timezone=True), nullable=False)
    arrival_time = Column(DateTime(timezone=True), nullable=False)
    timezone_diff_hours = Column(Float, nullable=False)
    direction = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    schedule_items = relationship("ScheduleItem", back_populates="trip", cascade="all, delete-orphan", order_by="ScheduleItem.start_time")

class ScheduleItem(Base):
    __tablename__ = "schedule_items"
    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    item_type = Column(SQLEnum(ScheduleItemType), nullable=False)
    phase = Column(SQLEnum(TripPhase), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Integer, default=0)
    trip = relationship("Trip", back_populates="schedule_items")

# ============== Schemas ==============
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

# ============== Flight API Service ==============
AIRPORT_TIMEZONES = {
    "JFK": "America/New_York", "EWR": "America/New_York", "LAX": "America/Los_Angeles",
    "SFO": "America/Los_Angeles", "ORD": "America/Chicago", "LHR": "Europe/London",
    "CDG": "Europe/Paris", "NRT": "Asia/Tokyo", "HND": "Asia/Tokyo",
    "SIN": "Asia/Singapore", "HKG": "Asia/Hong_Kong", "DXB": "Asia/Dubai",
    "SYD": "Australia/Sydney", "ICN": "Asia/Seoul", "BKK": "Asia/Bangkok",
}

async def search_flight(flight_number: str) -> Optional[FlightSearchResponse]:
    api_key = os.environ.get("AVIATIONSTACK_API_KEY", "")
    if api_key:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    "http://api.aviationstack.com/v1/flights",
                    params={"access_key": api_key, "flight_iata": flight_number}
                )
                data = response.json()
                if data.get("data") and len(data["data"]) > 0:
                    flight = data["data"][0]
                    dep = flight.get("departure", {})
                    arr = flight.get("arrival", {})
                    dep_tz = dep.get("timezone") or AIRPORT_TIMEZONES.get(dep.get("iata", ""), "UTC")
                    arr_tz = arr.get("timezone") or AIRPORT_TIMEZONES.get(arr.get("iata", ""), "UTC")

                    # Parse local times and localize
                    dep_str = (dep.get("scheduled") or "")[:19]
                    arr_str = (arr.get("scheduled") or "")[:19]
                    if dep_str and arr_str:
                        dep_naive = datetime.fromisoformat(dep_str)
                        arr_naive = datetime.fromisoformat(arr_str)
                        dep_time = pytz.timezone(dep_tz).localize(dep_naive)
                        arr_time = pytz.timezone(arr_tz).localize(arr_naive)

                        return FlightSearchResponse(
                            flight_number=flight.get("flight", {}).get("iata", flight_number.upper()),
                            airline=flight.get("airline", {}).get("name", "Unknown"),
                            origin_city=dep.get("airport", ""),
                            origin_airport=dep.get("iata", ""),
                            origin_timezone=dep_tz,
                            destination_city=arr.get("airport", ""),
                            destination_airport=arr.get("iata", ""),
                            destination_timezone=arr_tz,
                            departure_time=dep_time,
                            arrival_time=arr_time,
                            status=flight.get("flight_status"),
                        )
        except Exception as e:
            print(f"AviationStack API error: {e}")
            pass

    # Mock data fallback
    mock_routes = {
        "UA100": ("SFO", "America/Los_Angeles", "EWR", "America/New_York", 5.5),
        "BA178": ("LHR", "Europe/London", "JFK", "America/New_York", 8.0),
        "SQ21": ("SIN", "Asia/Singapore", "EWR", "America/New_York", 18.5),
        "SQ22": ("EWR", "America/New_York", "SIN", "Asia/Singapore", 18.5),
        "QF11": ("SYD", "Australia/Sydney", "LAX", "America/Los_Angeles", 13.5),
        "CX880": ("HKG", "Asia/Hong_Kong", "JFK", "America/New_York", 16.0),
    }
    route = mock_routes.get(flight_number.upper())
    now = datetime.now(pytz.UTC)
    if route:
        dep_time = (now + timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
        arr_time = dep_time + timedelta(hours=route[4])
        return FlightSearchResponse(
            flight_number=flight_number.upper(), airline="Mock Airline",
            origin_city=f"{route[0]} International", origin_airport=route[0], origin_timezone=route[1],
            destination_city=f"{route[2]} International", destination_airport=route[2], destination_timezone=route[3],
            departure_time=dep_time, arrival_time=arr_time, status="scheduled",
        )
    return None

# ============== Circadian Engine ==============
MAX_FLIGHT_SLEEP = 5
MAX_AWAKE_STRETCH = 6

def calculate_schedule(origin_tz: str, dest_tz: str, departure: datetime, arrival: datetime):
    origin = pytz.timezone(origin_tz)
    dest = pytz.timezone(dest_tz)

    now_naive = datetime.utcnow()
    origin_offset = origin.localize(now_naive).utcoffset().total_seconds() / 3600
    dest_offset = dest.localize(now_naive).utcoffset().total_seconds() / 3600
    tz_diff = dest_offset - origin_offset
    direction = "eastward" if tz_diff > 0 else "westward"

    items = []
    day_before = (departure - timedelta(days=1)).astimezone(origin)

    # Pre-flight
    if direction == "eastward":
        items.append({
            "item_type": ScheduleItemType.SLEEP, "phase": TripPhase.PRE_FLIGHT,
            "start_time": day_before.replace(hour=7), "end_time": day_before.replace(hour=22),
            "title": "Night Before: Sleep Early",
            "description": "🎯 Goal: Shift your body clock forward\n\n😴 Go to bed by 10 PM (1-2 hrs earlier)\n⏰ Wake up at 6 AM\n☀️ Get bright morning light 7-9 AM\n🕶️ Avoid screens after 8 PM\n☕ No caffeine after 2 PM"
        })
    else:
        items.append({
            "item_type": ScheduleItemType.WAKE, "phase": TripPhase.PRE_FLIGHT,
            "start_time": day_before.replace(hour=18), "end_time": (day_before + timedelta(days=1)).replace(hour=1),
            "title": "Night Before: Stay Up Late",
            "description": "🎯 Goal: Shift your body clock back\n\n🌙 Stay up until 1 AM (2-3 hrs later)\n⏰ Sleep in until 9 AM\n🕶️ Avoid bright morning light\n☀️ Seek light 6-9 PM\n☕ Caffeine OK until 6 PM"
        })

    # In-flight
    flight_hours = max(1, int((arrival - departure).total_seconds() / 3600))
    dest_at_dep = departure.astimezone(dest)
    dest_at_arr = arrival.astimezone(dest)

    desc = [f"🛫 {flight_hours}h flight\n"]
    if flight_hours > 6:
        desc.append(f"📍 Destination time at takeoff: {dest_at_dep.strftime('%I:%M %p')}")
        desc.append(f"📍 Destination time at landing: {dest_at_arr.strftime('%I:%M %p')}\n")

        # Find sleep window
        sleep_start = None
        for h in range(flight_hours):
            hour = (departure + timedelta(hours=h)).astimezone(dest).hour
            if (hour >= 22 or hour < 5) and sleep_start is None:
                sleep_start = h
                break

        if sleep_start is not None:
            sleep_end = min(sleep_start + MAX_FLIGHT_SLEEP, flight_hours)
            if sleep_start > 0:
                if sleep_start > MAX_AWAKE_STRETCH:
                    desc.append(f"👀 First {MAX_AWAKE_STRETCH} hours: Stay awake")
                    desc.append(f"😴 Hours {MAX_AWAKE_STRETCH+1}-{sleep_start}: Light rest OK")
                else:
                    desc.append(f"👀 First {sleep_start} hours: Stay awake")
            dest_sleep_start = (departure + timedelta(hours=sleep_start)).astimezone(dest)
            dest_sleep_end = (departure + timedelta(hours=sleep_end)).astimezone(dest)
            desc.append(f"😴 Hours {sleep_start+1}-{sleep_end}: SLEEP ({dest_sleep_start.strftime('%I%p')}-{dest_sleep_end.strftime('%I%p')})")
            if sleep_end < flight_hours:
                desc.append(f"👀 Last {flight_hours - sleep_end} hours: Wake up, prepare")
        else:
            desc.append("👀 Stay awake - daytime at destination")

        desc.append("\n💧 Drink water hourly\n☕ No caffeine last 6 hours")
    else:
        desc.append("💧 Stay hydrated")

    items.append({
        "item_type": ScheduleItemType.WAKE, "phase": TripPhase.IN_FLIGHT,
        "start_time": departure, "end_time": arrival,
        "title": f"During Flight ({flight_hours}h)",
        "description": "\n".join(desc)
    })

    # Post-flight (arrival day only)
    arrival_local = arrival.astimezone(dest)
    if arrival_local.hour < 18:
        items.append({
            "item_type": ScheduleItemType.WAKE, "phase": TripPhase.POST_FLIGHT,
            "start_time": arrival_local, "end_time": arrival_local.replace(hour=22),
            "title": "Arrival Day: Push Through",
            "description": f"🎯 You arrive at {arrival_local.strftime('%I:%M %p')} local\n\n🚫 No napping until 10 PM\n☀️ Get outside immediately\n🍽️ Eat at local times\n☕ No caffeine after 2 PM"
        })
    else:
        items.append({
            "item_type": ScheduleItemType.SLEEP, "phase": TripPhase.POST_FLIGHT,
            "start_time": arrival_local, "end_time": (arrival_local + timedelta(days=1)).replace(hour=7),
            "title": "Arrival Day: Rest Soon",
            "description": f"🎯 You arrive at {arrival_local.strftime('%I:%M %p')} local\n\n😴 Bed by 11 PM\n🌙 Keep room dark\n⏰ Set alarm for 7 AM"
        })

    return items, tz_diff, direction

# ============== FastAPI App ==============
app = FastAPI(title="JetLagBuster API", version="1.0.0")

# Allow all origins for Vercel deployment
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "JetLagBuster API", "version": "1.0.0"}

@app.get("/api/health")
async def health():
    return {"status": "healthy"}

@app.get("/api/flights/search/{flight_number}", response_model=FlightSearchResponse)
async def api_search_flight(flight_number: str):
    result = await search_flight(flight_number)
    if not result:
        raise HTTPException(status_code=404, detail="Flight not found")
    return result

@app.post("/api/trips/", response_model=TripResponse)
async def create_trip(trip_data: TripCreate, db: Session = Depends(get_db)):
    origin = pytz.timezone(trip_data.origin_timezone)
    dest = pytz.timezone(trip_data.destination_timezone)
    now_naive = datetime.utcnow()
    tz_diff = (dest.localize(now_naive).utcoffset().total_seconds() - origin.localize(now_naive).utcoffset().total_seconds()) / 3600
    direction = "eastward" if tz_diff > 0 else "westward"

    trip = Trip(
        flight_number=trip_data.flight_number, origin_city=trip_data.origin_city,
        origin_timezone=trip_data.origin_timezone, destination_city=trip_data.destination_city,
        destination_timezone=trip_data.destination_timezone, departure_time=trip_data.departure_time,
        arrival_time=trip_data.arrival_time, timezone_diff_hours=tz_diff, direction=direction,
        created_at=datetime.now(pytz.UTC),
    )
    db.add(trip)
    db.flush()

    schedule_items, _, _ = calculate_schedule(
        trip_data.origin_timezone, trip_data.destination_timezone,
        trip_data.departure_time, trip_data.arrival_time
    )
    for item in schedule_items:
        db.add(ScheduleItem(trip_id=trip.id, **item))

    db.commit()
    db.refresh(trip)
    return trip

@app.get("/api/trips/", response_model=List[TripResponse])
async def get_trips(db: Session = Depends(get_db)):
    return db.query(Trip).order_by(Trip.departure_time.desc()).all()

@app.get("/api/trips/{trip_id}", response_model=TripResponse)
async def get_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip

@app.delete("/api/trips/{trip_id}")
async def delete_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.query(Trip).filter(Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    db.delete(trip)
    db.commit()
    return {"message": "Trip deleted"}

@app.patch("/api/trips/{trip_id}/schedule/{item_id}/complete")
async def mark_complete(trip_id: int, item_id: int, db: Session = Depends(get_db)):
    item = db.query(ScheduleItem).filter(ScheduleItem.id == item_id, ScheduleItem.trip_id == trip_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    item.completed = 1
    db.commit()
    return {"message": "Completed"}

# Vercel serverless handler
# Export as 'handler' for Vercel Python runtime
_mangum_handler = Mangum(app, lifespan="off")

def handler(event, context):
    return _mangum_handler(event, context)
