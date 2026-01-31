import { useState, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { format, differenceInMinutes, isPast, isFuture } from 'date-fns'
import { Trip, getTrip, getCachedTrip, cacheTrip, markItemComplete } from '../services/api'
import ActionCard from '../components/ActionCard'
import { useNotifications } from '../hooks/useNotifications'

export default function Timeline() {
  const { tripId } = useParams<{ tripId: string }>()
  const [trip, setTrip] = useState<Trip | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [now, setNow] = useState(new Date())

  const { enabled: notificationsEnabled, permission, enableNotifications } = useNotifications(
    trip?.schedule_items || []
  )

  useEffect(() => {
    const interval = setInterval(() => setNow(new Date()), 60000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    async function fetchTrip() {
      if (!tripId) return
      try {
        const data = await getTrip(parseInt(tripId))
        setTrip(data)
        cacheTrip(data)
        setError(null)
      } catch {
        const cached = getCachedTrip(parseInt(tripId))
        if (cached) {
          setTrip(cached)
          setError('Offline mode - showing cached data')
        } else {
          setError('Trip not found')
        }
      } finally {
        setLoading(false)
      }
    }
    fetchTrip()
  }, [tripId])

  const handleComplete = async (itemId: number) => {
    if (!trip) return
    try {
      await markItemComplete(trip.id, itemId)
      setTrip({
        ...trip,
        schedule_items: trip.schedule_items.map(item =>
          item.id === itemId ? { ...item, completed: true } : item
        ),
      })
    } catch {
      alert('Failed to mark as complete')
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-slate-400">Loading...</div>
      </div>
    )
  }

  if (!trip) {
    return (
      <div className="text-center py-12">
        <h2 className="text-xl font-semibold mb-4">Trip not found</h2>
        <Link to="/" className="btn-primary">Back to Dashboard</Link>
      </div>
    )
  }

  // Group items by phase
  const sortByTime = (items: typeof trip.schedule_items) =>
    [...items].sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())

  const preFlightItems = sortByTime(trip.schedule_items.filter(item => item.phase === 'pre_flight'))
  const inFlightItems = sortByTime(trip.schedule_items.filter(item => item.phase === 'in_flight'))
  const postFlightItems = sortByTime(trip.schedule_items.filter(item => item.phase === 'post_flight'))

  const allItems = [...preFlightItems, ...inFlightItems, ...postFlightItems]

  // Find next upcoming item
  const currentItem = allItems.find(
    item => !item.completed && isPast(new Date(item.start_time)) &&
    (item.end_time ? isFuture(new Date(item.end_time)) : true)
  )
  const nextItem = allItems.find(
    item => !item.completed && isFuture(new Date(item.start_time))
  )

  // Calculate countdown to next action
  const minutesToNext = nextItem
    ? differenceInMinutes(new Date(nextItem.start_time), now)
    : null

  return (
    <div>
      <div className="mb-8">
        <Link to="/" className="text-primary-400 hover:text-primary-300 text-sm mb-4 inline-block">
          ← Back to Dashboard
        </Link>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-3xl font-bold mb-2">
              {trip.origin_city.split(' ')[0]} → {trip.destination_city.split(' ')[0]}
            </h1>
            <p className="text-slate-400">
              {trip.flight_number && `${trip.flight_number} · `}
              {format(new Date(trip.departure_time), 'MMM d, yyyy')}
            </p>
          </div>
          <div className="text-right space-y-2">
            <div
              className={`inline-block px-4 py-2 rounded-lg ${
                trip.direction === 'eastward'
                  ? 'bg-amber-900/50 text-amber-400'
                  : 'bg-blue-900/50 text-blue-400'
              }`}
            >
              <span className="text-2xl mr-2">
                {trip.direction === 'eastward' ? '🌅' : '🌆'}
              </span>
              {Math.abs(trip.timezone_diff_hours)}h {trip.direction === 'eastward' ? 'Eastward' : 'Westward'}
            </div>
            <div>
              {permission === 'denied' ? (
                <span className="text-xs text-slate-500">Notifications blocked</span>
              ) : notificationsEnabled ? (
                <span className="text-xs text-green-400">Notifications on</span>
              ) : (
                <button
                  onClick={enableNotifications}
                  className="text-xs bg-slate-700 hover:bg-slate-600 px-3 py-1 rounded-lg transition-colors"
                >
                  Enable Notifications
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Flight Details Card */}
      <div className="card mb-6 bg-slate-800/50">
        <h2 className="text-lg font-semibold mb-4 text-slate-300">Flight Details</h2>
        <div className="grid grid-cols-2 gap-6">
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wide mb-1">Departure</p>
            <p className="text-lg font-semibold">{trip.origin_city}</p>
            <p className="text-slate-400">{trip.origin_timezone}</p>
            <p className="text-primary-400 font-medium mt-1">
              {format(new Date(trip.departure_time), 'MMM d, yyyy · h:mm a')}
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wide mb-1">Arrival</p>
            <p className="text-lg font-semibold">{trip.destination_city}</p>
            <p className="text-slate-400">{trip.destination_timezone}</p>
            <p className="text-primary-400 font-medium mt-1">
              {format(new Date(trip.arrival_time), 'MMM d, yyyy · h:mm a')}
            </p>
          </div>
        </div>
        <div className="mt-4 pt-4 border-t border-slate-700 flex items-center justify-between text-sm">
          <span className="text-slate-400">
            Timezone shift: <span className="text-white font-medium">{trip.timezone_diff_hours > 0 ? '+' : ''}{trip.timezone_diff_hours} hours</span>
          </span>
          <span className="text-slate-400">
            Flight duration: <span className="text-white font-medium">
              {Math.round((new Date(trip.arrival_time).getTime() - new Date(trip.departure_time).getTime()) / (1000 * 60 * 60))}h
            </span>
          </span>
        </div>
      </div>

      {/* Countdown Card */}
      {(currentItem || nextItem) && (
        <div className="card bg-primary-900/30 border border-primary-700 mb-6">
          <div className="flex items-center justify-between">
            <div>
              {currentItem ? (
                <>
                  <p className="text-primary-400 text-sm font-medium mb-1">Currently Active</p>
                  <h3 className="text-xl font-semibold">{currentItem.title}</h3>
                </>
              ) : nextItem && minutesToNext !== null ? (
                <>
                  <p className="text-primary-400 text-sm font-medium mb-1">Next Action</p>
                  <h3 className="text-xl font-semibold">{nextItem.title}</h3>
                  <p className="text-slate-400 text-sm mt-1">
                    {minutesToNext < 60
                      ? `in ${minutesToNext} minutes`
                      : `in ${Math.floor(minutesToNext / 60)}h ${minutesToNext % 60}m`}
                  </p>
                </>
              ) : null}
            </div>
            <div className="text-4xl">
              {currentItem?.item_type === 'sleep' && '😴'}
              {currentItem?.item_type === 'light_seek' && '☀️'}
              {currentItem?.item_type === 'light_avoid' && '🕶️'}
              {currentItem?.item_type === 'caffeine_avoid' && '🚫'}
              {!currentItem && nextItem && '⏰'}
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="bg-yellow-900/30 border border-yellow-700 text-yellow-400 px-4 py-3 rounded-lg mb-6">
          {error}
        </div>
      )}

      {/* Schedule by Phase */}
      <div className="space-y-8">
        {/* Before Flight */}
        {preFlightItems.length > 0 && (
          <section>
            <h2 className="text-lg font-semibold text-amber-400 mb-4 flex items-center gap-2">
              <span>✈️</span> Before Flight
            </h2>
            <div className="space-y-3">
              {preFlightItems.map(item => (
                <ActionCard
                  key={item.id}
                  item={item}
                  onComplete={() => handleComplete(item.id)}
                  isNext={!item.completed && (item === currentItem || item === nextItem)}
                />
              ))}
            </div>
          </section>
        )}

        {/* During Flight */}
        {inFlightItems.length > 0 && (
          <section>
            <h2 className="text-lg font-semibold text-blue-400 mb-4 flex items-center gap-2">
              <span>🛫</span> During Flight
            </h2>
            <div className="space-y-3">
              {inFlightItems.map(item => (
                <ActionCard
                  key={item.id}
                  item={item}
                  onComplete={() => handleComplete(item.id)}
                  isNext={!item.completed && (item === currentItem || item === nextItem)}
                />
              ))}
            </div>
          </section>
        )}

        {/* After Arrival */}
        {postFlightItems.length > 0 && (
          <section>
            <h2 className="text-lg font-semibold text-green-400 mb-4 flex items-center gap-2">
              <span>🛬</span> After Arrival
            </h2>
            <div className="space-y-3">
              {postFlightItems.map(item => (
                <ActionCard
                  key={item.id}
                  item={item}
                  onComplete={() => handleComplete(item.id)}
                  isNext={!item.completed && (item === currentItem || item === nextItem)}
                />
              ))}
            </div>
          </section>
        )}
      </div>

      {/* Summary Stats */}
      <div className="mt-8 grid grid-cols-3 gap-4">
        <div className="card text-center">
          <p className="text-3xl font-bold text-primary-400">
            {trip.schedule_items.filter(i => i.completed).length}
          </p>
          <p className="text-sm text-slate-400">Completed</p>
        </div>
        <div className="card text-center">
          <p className="text-3xl font-bold text-amber-400">
            {trip.schedule_items.filter(i => !i.completed && isPast(new Date(i.start_time))).length}
          </p>
          <p className="text-sm text-slate-400">In Progress</p>
        </div>
        <div className="card text-center">
          <p className="text-3xl font-bold text-slate-400">
            {trip.schedule_items.filter(i => !i.completed && isFuture(new Date(i.start_time))).length}
          </p>
          <p className="text-sm text-slate-400">Upcoming</p>
        </div>
      </div>
    </div>
  )
}
