const API_BASE = '/api'

export interface FlightSearchResponse {
  flight_number: string
  airline: string
  origin_city: string
  origin_airport: string
  origin_timezone: string
  destination_city: string
  destination_airport: string
  destination_timezone: string
  departure_time: string
  arrival_time: string
  status: string | null
}

export interface ScheduleItem {
  id: number
  item_type: string
  phase: string
  start_time: string
  end_time: string | null
  title: string
  description: string | null
  completed: boolean
}

export interface Trip {
  id: number
  flight_number: string | null
  origin_city: string
  origin_timezone: string
  destination_city: string
  destination_timezone: string
  departure_time: string
  arrival_time: string
  timezone_diff_hours: number
  direction: string
  created_at: string
  schedule_items: ScheduleItem[]
}

export interface TripCreate {
  flight_number?: string
  origin_city: string
  origin_timezone: string
  destination_city: string
  destination_timezone: string
  departure_time: string
  arrival_time: string
}

export async function searchFlight(flightNumber: string): Promise<FlightSearchResponse> {
  const response = await fetch(`${API_BASE}/flights/search/${flightNumber}`)
  if (!response.ok) {
    throw new Error('Flight not found')
  }
  return response.json()
}

export async function createTrip(trip: TripCreate): Promise<Trip> {
  const response = await fetch(`${API_BASE}/trips/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(trip),
  })
  if (!response.ok) {
    throw new Error('Failed to create trip')
  }
  return response.json()
}

export async function getTrips(): Promise<Trip[]> {
  const response = await fetch(`${API_BASE}/trips/`)
  if (!response.ok) {
    throw new Error('Failed to fetch trips')
  }
  return response.json()
}

export async function getTrip(tripId: number): Promise<Trip> {
  const response = await fetch(`${API_BASE}/trips/${tripId}`)
  if (!response.ok) {
    throw new Error('Trip not found')
  }
  return response.json()
}

export async function deleteTrip(tripId: number): Promise<void> {
  const response = await fetch(`${API_BASE}/trips/${tripId}`, {
    method: 'DELETE',
  })
  if (!response.ok) {
    throw new Error('Failed to delete trip')
  }
}

export async function markItemComplete(tripId: number, itemId: number): Promise<void> {
  const response = await fetch(`${API_BASE}/trips/${tripId}/schedule/${itemId}/complete`, {
    method: 'PATCH',
  })
  if (!response.ok) {
    throw new Error('Failed to mark item complete')
  }
}

// Cache trips for offline access
export function cacheTrips(trips: Trip[]): void {
  localStorage.setItem('cached_trips', JSON.stringify(trips))
}

export function getCachedTrips(): Trip[] | null {
  const cached = localStorage.getItem('cached_trips')
  return cached ? JSON.parse(cached) : null
}

export function cacheTrip(trip: Trip): void {
  localStorage.setItem(`cached_trip_${trip.id}`, JSON.stringify(trip))
}

export function getCachedTrip(tripId: number): Trip | null {
  const cached = localStorage.getItem(`cached_trip_${tripId}`)
  return cached ? JSON.parse(cached) : null
}
