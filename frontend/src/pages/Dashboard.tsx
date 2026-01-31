import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Trip, getTrips, deleteTrip, getCachedTrips, cacheTrips } from '../services/api'
import TripCard from '../components/TripCard'

export default function Dashboard() {
  const [trips, setTrips] = useState<Trip[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    async function fetchTrips() {
      try {
        const data = await getTrips()
        setTrips(data)
        cacheTrips(data)
        setError(null)
      } catch {
        // Try cached data
        const cached = getCachedTrips()
        if (cached) {
          setTrips(cached)
          setError('Offline mode - showing cached data')
        } else {
          setError('Failed to load trips')
        }
      } finally {
        setLoading(false)
      }
    }
    fetchTrips()
  }, [])

  const handleDelete = async (tripId: number) => {
    if (!confirm('Are you sure you want to delete this trip?')) return
    try {
      await deleteTrip(tripId)
      setTrips(trips.filter(t => t.id !== tripId))
    } catch {
      alert('Failed to delete trip')
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-slate-400">Loading...</div>
      </div>
    )
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">Your Trips</h1>
          <p className="text-slate-400">
            Manage your jet lag mitigation schedules
          </p>
        </div>
        <Link to="/create" className="btn-primary">
          + New Trip
        </Link>
      </div>

      {error && (
        <div className="bg-yellow-900/30 border border-yellow-700 text-yellow-400 px-4 py-3 rounded-lg mb-6">
          {error}
        </div>
      )}

      {trips.length === 0 ? (
        <div className="card text-center py-12">
          <div className="text-6xl mb-4">✈️</div>
          <h2 className="text-xl font-semibold mb-2">No trips yet</h2>
          <p className="text-slate-400 mb-6">
            Create your first trip to get a personalized jet lag schedule
          </p>
          <Link to="/create" className="btn-primary">
            Create Your First Trip
          </Link>
        </div>
      ) : (
        <div className="grid gap-6">
          {trips.map(trip => (
            <TripCard
              key={trip.id}
              trip={trip}
              onDelete={() => handleDelete(trip.id)}
            />
          ))}
        </div>
      )}

      <div className="mt-12 card bg-slate-800/50">
        <h3 className="font-semibold mb-3">How JetLagBuster Works</h3>
        <div className="grid md:grid-cols-3 gap-4 text-sm text-slate-400">
          <div className="flex gap-3">
            <span className="text-2xl">☀️</span>
            <div>
              <p className="font-medium text-slate-300">Light Exposure</p>
              <p>Timed light helps shift your circadian rhythm</p>
            </div>
          </div>
          <div className="flex gap-3">
            <span className="text-2xl">😴</span>
            <div>
              <p className="font-medium text-slate-300">Sleep Timing</p>
              <p>Strategic sleep windows for faster adjustment</p>
            </div>
          </div>
          <div className="flex gap-3">
            <span className="text-2xl">☕</span>
            <div>
              <p className="font-medium text-slate-300">Caffeine Cutoffs</p>
              <p>Optimize caffeine to protect sleep quality</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
