import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { searchFlight, createTrip, FlightSearchResponse, cacheTrip } from '../services/api'

const COMMON_TIMEZONES = [
  { value: 'America/New_York', label: 'New York (EST/EDT)' },
  { value: 'America/Chicago', label: 'Chicago (CST/CDT)' },
  { value: 'America/Denver', label: 'Denver (MST/MDT)' },
  { value: 'America/Los_Angeles', label: 'Los Angeles (PST/PDT)' },
  { value: 'America/Toronto', label: 'Toronto (EST/EDT)' },
  { value: 'America/Vancouver', label: 'Vancouver (PST/PDT)' },
  { value: 'Europe/London', label: 'London (GMT/BST)' },
  { value: 'Europe/Paris', label: 'Paris (CET/CEST)' },
  { value: 'Europe/Berlin', label: 'Berlin (CET/CEST)' },
  { value: 'Europe/Amsterdam', label: 'Amsterdam (CET/CEST)' },
  { value: 'Asia/Tokyo', label: 'Tokyo (JST)' },
  { value: 'Asia/Shanghai', label: 'Shanghai (CST)' },
  { value: 'Asia/Hong_Kong', label: 'Hong Kong (HKT)' },
  { value: 'Asia/Singapore', label: 'Singapore (SGT)' },
  { value: 'Asia/Dubai', label: 'Dubai (GST)' },
  { value: 'Asia/Seoul', label: 'Seoul (KST)' },
  { value: 'Australia/Sydney', label: 'Sydney (AEST/AEDT)' },
  { value: 'Australia/Melbourne', label: 'Melbourne (AEST/AEDT)' },
]

export default function CreateTrip() {
  const navigate = useNavigate()
  const [mode, setMode] = useState<'flight' | 'manual'>('flight')
  const [flightNumber, setFlightNumber] = useState('')
  const [flightData, setFlightData] = useState<FlightSearchResponse | null>(null)
  const [searching, setSearching] = useState(false)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Flight mode date/time overrides
  const [flightDepDate, setFlightDepDate] = useState('')
  const [flightDepTime, setFlightDepTime] = useState('')
  const [flightArrDate, setFlightArrDate] = useState('')
  const [flightArrTime, setFlightArrTime] = useState('')

  // Manual entry fields
  const [originCity, setOriginCity] = useState('')
  const [originTimezone, setOriginTimezone] = useState('America/New_York')
  const [destCity, setDestCity] = useState('')
  const [destTimezone, setDestTimezone] = useState('Europe/London')
  const [departureDate, setDepartureDate] = useState('')
  const [departureTime, setDepartureTime] = useState('')
  const [arrivalDate, setArrivalDate] = useState('')
  const [arrivalTime, setArrivalTime] = useState('')

  const handleFlightSearch = async () => {
    if (!flightNumber.trim()) return
    setSearching(true)
    setError(null)
    try {
      const data = await searchFlight(flightNumber.trim().toUpperCase())
      setFlightData(data)
      // Pre-fill dates from API response
      const depDate = new Date(data.departure_time)
      const arrDate = new Date(data.arrival_time)
      setFlightDepDate(depDate.toISOString().split('T')[0])
      setFlightDepTime(depDate.toTimeString().slice(0, 5))
      setFlightArrDate(arrDate.toISOString().split('T')[0])
      setFlightArrTime(arrDate.toTimeString().slice(0, 5))
    } catch {
      setError('Flight not found. Try entering details manually.')
    } finally {
      setSearching(false)
    }
  }

  const handleCreateFromFlight = async () => {
    if (!flightData || !flightDepDate || !flightDepTime || !flightArrDate || !flightArrTime) {
      setError('Please fill in departure and arrival dates/times')
      return
    }
    setCreating(true)
    setError(null)
    try {
      const trip = await createTrip({
        flight_number: flightData.flight_number,
        origin_city: flightData.origin_city,
        origin_timezone: flightData.origin_timezone,
        destination_city: flightData.destination_city,
        destination_timezone: flightData.destination_timezone,
        departure_time: `${flightDepDate}T${flightDepTime}:00`,
        arrival_time: `${flightArrDate}T${flightArrTime}:00`,
      })
      cacheTrip(trip)
      navigate(`/trip/${trip.id}`)
    } catch {
      setError('Failed to create trip')
    } finally {
      setCreating(false)
    }
  }

  const handleCreateManual = async () => {
    if (!originCity || !destCity || !departureDate || !departureTime || !arrivalDate || !arrivalTime) {
      setError('Please fill in all fields')
      return
    }
    setCreating(true)
    setError(null)
    try {
      const trip = await createTrip({
        origin_city: originCity,
        origin_timezone: originTimezone,
        destination_city: destCity,
        destination_timezone: destTimezone,
        departure_time: `${departureDate}T${departureTime}:00`,
        arrival_time: `${arrivalDate}T${arrivalTime}:00`,
      })
      cacheTrip(trip)
      navigate(`/trip/${trip.id}`)
    } catch {
      setError('Failed to create trip')
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold mb-2">New Trip</h1>
      <p className="text-slate-400 mb-8">
        Enter your flight details to generate a personalized jet lag schedule
      </p>

      <div className="flex gap-2 mb-6">
        <button
          onClick={() => setMode('flight')}
          className={`px-4 py-2 rounded-lg transition-colors ${
            mode === 'flight' ? 'bg-primary-600 text-white' : 'bg-slate-700 text-slate-300'
          }`}
        >
          Search by Flight
        </button>
        <button
          onClick={() => setMode('manual')}
          className={`px-4 py-2 rounded-lg transition-colors ${
            mode === 'manual' ? 'bg-primary-600 text-white' : 'bg-slate-700 text-slate-300'
          }`}
        >
          Enter Manually
        </button>
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-400 px-4 py-3 rounded-lg mb-6">
          {error}
        </div>
      )}

      {mode === 'flight' ? (
        <div className="card">
          <div className="mb-6">
            <label className="label">Flight Number</label>
            <div className="flex gap-3">
              <input
                type="text"
                value={flightNumber}
                onChange={(e) => setFlightNumber(e.target.value.toUpperCase())}
                placeholder="e.g., BA178"
                className="input flex-1"
                onKeyDown={(e) => e.key === 'Enter' && handleFlightSearch()}
              />
              <button
                onClick={handleFlightSearch}
                disabled={searching || !flightNumber.trim()}
                className="btn-primary"
              >
                {searching ? 'Searching...' : 'Search'}
              </button>
            </div>
            <p className="text-sm text-slate-500 mt-2">
              Try: BA178, UA100, SQ21, QF11, CX880 (mock data available)
            </p>
          </div>

          {flightData && (
            <div className="border border-slate-600 rounded-lg p-4 mb-6">
              <h3 className="font-semibold mb-3">Flight Found</h3>
              <div className="grid grid-cols-2 gap-4 text-sm mb-4">
                <div>
                  <p className="text-slate-400">Flight</p>
                  <p className="font-medium">{flightData.flight_number} - {flightData.airline}</p>
                </div>
                <div>
                  <p className="text-slate-400">Route</p>
                  <p className="font-medium">{flightData.origin_airport} → {flightData.destination_airport}</p>
                </div>
              </div>

              <div className="border-t border-slate-600 pt-4 mt-4">
                <h4 className="text-sm font-medium text-slate-300 mb-3">Select Your Travel Dates</h4>
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div>
                    <label className="label">Departure Date</label>
                    <input
                      type="date"
                      value={flightDepDate}
                      onChange={(e) => setFlightDepDate(e.target.value)}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Departure Time ({flightData.origin_timezone.split('/')[1]})</label>
                    <input
                      type="time"
                      value={flightDepTime}
                      onChange={(e) => setFlightDepTime(e.target.value)}
                      className="input"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="label">Arrival Date</label>
                    <input
                      type="date"
                      value={flightArrDate}
                      onChange={(e) => setFlightArrDate(e.target.value)}
                      className="input"
                    />
                  </div>
                  <div>
                    <label className="label">Arrival Time ({flightData.destination_timezone.split('/')[1]})</label>
                    <input
                      type="time"
                      value={flightArrTime}
                      onChange={(e) => setFlightArrTime(e.target.value)}
                      className="input"
                    />
                  </div>
                </div>
              </div>

              <button
                onClick={handleCreateFromFlight}
                disabled={creating}
                className="btn-primary w-full mt-4"
              >
                {creating ? 'Creating...' : 'Create Schedule'}
              </button>
            </div>
          )}
        </div>
      ) : (
        <div className="card">
          <div className="grid grid-cols-2 gap-4 mb-6">
            <div>
              <label className="label">Origin City</label>
              <input
                type="text"
                value={originCity}
                onChange={(e) => setOriginCity(e.target.value)}
                placeholder="e.g., San Francisco"
                className="input"
              />
            </div>
            <div>
              <label className="label">Origin Timezone</label>
              <select
                value={originTimezone}
                onChange={(e) => setOriginTimezone(e.target.value)}
                className="input"
              >
                {COMMON_TIMEZONES.map(tz => (
                  <option key={tz.value} value={tz.value}>{tz.label}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 mb-6">
            <div>
              <label className="label">Destination City</label>
              <input
                type="text"
                value={destCity}
                onChange={(e) => setDestCity(e.target.value)}
                placeholder="e.g., London"
                className="input"
              />
            </div>
            <div>
              <label className="label">Destination Timezone</label>
              <select
                value={destTimezone}
                onChange={(e) => setDestTimezone(e.target.value)}
                className="input"
              >
                {COMMON_TIMEZONES.map(tz => (
                  <option key={tz.value} value={tz.value}>{tz.label}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 mb-6">
            <div>
              <label className="label">Departure Date</label>
              <input
                type="date"
                value={departureDate}
                onChange={(e) => setDepartureDate(e.target.value)}
                className="input"
              />
            </div>
            <div>
              <label className="label">Departure Time (Local)</label>
              <input
                type="time"
                value={departureTime}
                onChange={(e) => setDepartureTime(e.target.value)}
                className="input"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 mb-6">
            <div>
              <label className="label">Arrival Date</label>
              <input
                type="date"
                value={arrivalDate}
                onChange={(e) => setArrivalDate(e.target.value)}
                className="input"
              />
            </div>
            <div>
              <label className="label">Arrival Time (Local)</label>
              <input
                type="time"
                value={arrivalTime}
                onChange={(e) => setArrivalTime(e.target.value)}
                className="input"
              />
            </div>
          </div>

          <button
            onClick={handleCreateManual}
            disabled={creating}
            className="btn-primary w-full"
          >
            {creating ? 'Creating...' : 'Create Schedule'}
          </button>
        </div>
      )}
    </div>
  )
}
