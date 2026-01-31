-- JetLagBuster Database Schema for Supabase

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enum types
CREATE TYPE schedule_item_type AS ENUM (
  'sleep',
  'wake',
  'light_seek',
  'light_avoid',
  'caffeine_ok',
  'caffeine_avoid',
  'meal',
  'melatonin'
);

CREATE TYPE trip_phase AS ENUM (
  'pre_flight',
  'in_flight',
  'post_flight'
);

-- Trips table
CREATE TABLE trips (
  id SERIAL PRIMARY KEY,
  flight_number VARCHAR(20),
  origin_city VARCHAR(255) NOT NULL,
  origin_timezone VARCHAR(100) NOT NULL,
  destination_city VARCHAR(255) NOT NULL,
  destination_timezone VARCHAR(100) NOT NULL,
  departure_time TIMESTAMPTZ NOT NULL,
  arrival_time TIMESTAMPTZ NOT NULL,
  timezone_diff_hours FLOAT NOT NULL,
  direction VARCHAR(20) NOT NULL CHECK (direction IN ('eastward', 'westward')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Schedule items table
CREATE TABLE schedule_items (
  id SERIAL PRIMARY KEY,
  trip_id INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
  item_type schedule_item_type NOT NULL,
  phase trip_phase NOT NULL,
  start_time TIMESTAMPTZ NOT NULL,
  end_time TIMESTAMPTZ,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  completed INTEGER DEFAULT 0
);

-- Indexes for performance
CREATE INDEX idx_trips_departure_time ON trips(departure_time DESC);
CREATE INDEX idx_schedule_items_trip_id ON schedule_items(trip_id);
CREATE INDEX idx_schedule_items_start_time ON schedule_items(start_time);

-- Row Level Security (optional - enable if using Supabase Auth)
-- ALTER TABLE trips ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE schedule_items ENABLE ROW LEVEL SECURITY;
