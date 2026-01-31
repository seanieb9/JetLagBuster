import { format } from 'date-fns'
import { ScheduleItem } from '../services/api'

interface ActionCardProps {
  item: ScheduleItem
  onComplete?: () => void
  isNext?: boolean
}

const typeConfig: Record<string, { icon: string; color: string; bgColor: string }> = {
  sleep: { icon: '😴', color: 'text-purple-400', bgColor: 'bg-purple-900/30' },
  wake: { icon: '⏰', color: 'text-yellow-400', bgColor: 'bg-yellow-900/30' },
  light_seek: { icon: '☀️', color: 'text-amber-400', bgColor: 'bg-amber-900/30' },
  light_avoid: { icon: '🕶️', color: 'text-slate-400', bgColor: 'bg-slate-700/50' },
  caffeine_ok: { icon: '☕', color: 'text-orange-400', bgColor: 'bg-orange-900/30' },
  caffeine_avoid: { icon: '🚫', color: 'text-red-400', bgColor: 'bg-red-900/30' },
  meal: { icon: '🍽️', color: 'text-green-400', bgColor: 'bg-green-900/30' },
  melatonin: { icon: '💊', color: 'text-blue-400', bgColor: 'bg-blue-900/30' },
}

const phaseLabels: Record<string, string> = {
  pre_flight: 'Before Flight',
  in_flight: 'During Flight',
  post_flight: 'After Arrival',
}

export default function ActionCard({ item, onComplete, isNext }: ActionCardProps) {
  const config = typeConfig[item.item_type] || { icon: '📌', color: 'text-slate-400', bgColor: 'bg-slate-700/50' }
  const startTime = new Date(item.start_time)
  const endTime = item.end_time ? new Date(item.end_time) : null

  return (
    <div
      className={`rounded-xl p-4 transition-all ${config.bgColor} ${
        isNext ? 'ring-2 ring-primary-500 scale-[1.02]' : ''
      } ${item.completed ? 'opacity-50' : ''}`}
    >
      <div className="flex items-start gap-4">
        <div className="text-3xl">{config.icon}</div>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-xs font-medium px-2 py-0.5 rounded ${config.color} bg-slate-800`}>
              {phaseLabels[item.phase] || item.phase}
            </span>
            {isNext && (
              <span className="text-xs font-medium px-2 py-0.5 rounded bg-primary-600 text-white">
                Up Next
              </span>
            )}
          </div>
          <h3 className={`font-semibold ${config.color}`}>{item.title}</h3>
          <p className="text-sm text-slate-400 mt-2 whitespace-pre-line leading-relaxed">{item.description}</p>
          <div className="flex items-center gap-4 mt-3 text-sm text-slate-500">
            <span>
              {format(startTime, 'MMM d, h:mm a')}
              {endTime && ` - ${format(endTime, 'h:mm a')}`}
            </span>
          </div>
        </div>
        {!item.completed && onComplete && (
          <button
            onClick={onComplete}
            className="px-3 py-1.5 text-sm bg-slate-700 hover:bg-slate-600 rounded-lg transition-colors"
          >
            Done
          </button>
        )}
        {item.completed && (
          <span className="text-green-400 text-xl">✓</span>
        )}
      </div>
    </div>
  )
}
