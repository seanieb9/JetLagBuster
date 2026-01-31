from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Float
from sqlalchemy.orm import relationship
from ..database import Base
import enum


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
    direction = Column(String, nullable=False)  # "eastward" or "westward"
    created_at = Column(DateTime(timezone=True), nullable=False)

    schedule_items = relationship("ScheduleItem", back_populates="trip", cascade="all, delete-orphan", order_by="ScheduleItem.start_time")


class ScheduleItem(Base):
    __tablename__ = "schedule_items"

    id = Column(Integer, primary_key=True, index=True)
    trip_id = Column(Integer, ForeignKey("trips.id"), nullable=False)
    item_type = Column(Enum(ScheduleItemType), nullable=False)
    phase = Column(Enum(TripPhase), nullable=False)
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Integer, default=0)

    trip = relationship("Trip", back_populates="schedule_items")
