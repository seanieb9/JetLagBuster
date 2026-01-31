import { Link } from 'react-router-dom'
import { format } from 'date-fns'
import { Trip } from '../services/api'

interface TripCardProps {
  trip: Trip
  onDelete?: () => void
}

export default function TripCard({ trip, onDelete }: TripCardProps) {
  const departureDate = new Date(trip.departure_time)
  const arrivalDate = new Date(trip.arrival_time)
  const completedItems = trip.schedule_items.filter(item => item.completed).length
  const totalItems = trip.schedule_items.length
  const progress = totalItems > 0 ? (completedItems / totalItems) * 100 : 0

  return (
    <div className="card">
      <div className="flex items-start justify-between mb-4">
        <div>
          <div className="flex items-center gap-3 mb-2">
            <span className="text-2xl">
              {trip.direction === 'eastward' ? '🌅' : '🌆'}
            </span>
            <div>
              <h3 className="font-semibold text-lg">
                {trip.origin_city.split(' ')[0]} → {trip.destination_city.split(' ')[0]}
              </h3>
              {trip.flight_number && (
                <span className="text-sm text-slate-400">{trip.flight_number}</span>
              )}
            </div>
          </div>
          <div className="text-sm text-slate-400">
            <p>Depart: {format(departureDate, 'MMM d, yyyy h:mm a')}</p>
            <p>Arrive: {format(arrivalDate, 'MMM d, yyyy h:mm a')}</p>
          </div>
        </div>
        <div className="text-right">
          <div
            className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
              trip.direction === 'eastward'
                ? 'bg-amber-900/50 text-amber-400'
                : 'bg-blue-900/50 text-blue-400'
            }`}
          >
            {Math.abs(trip.timezone_diff_hours)}h {trip.direction === 'eastward' ? 'East' : 'West'}
          </div>
        </div>
      </div>

      <div className="mb-4">
        <div className="flex justify-between text-sm mb-1">
          <span className="text-slate-400">Progress</span>
          <span className="text-slate-400">{completedItems}/{totalItems} actions</span>
        </div>
        <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
          <div
            className="h-full bg-primary-500 transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      <div className="flex gap-3">
        <Link to={`/trip/${trip.id}`} className="btn-primary flex-1 text-center">
          View Schedule
        </Link>
        {onDelete && (
          <button onClick={onDelete} className="btn-secondary px-3" title="Delete trip">
            🗑️
          </button>
        )}
      </div>
    </div>
  )
}
