import { ScheduleItem } from './api'

export async function requestNotificationPermission(): Promise<boolean> {
  if (!('Notification' in window)) {
    console.log('This browser does not support notifications')
    return false
  }

  if (Notification.permission === 'granted') {
    return true
  }

  if (Notification.permission !== 'denied') {
    const permission = await Notification.requestPermission()
    return permission === 'granted'
  }

  return false
}

export function scheduleNotification(item: ScheduleItem, minutesBefore: number = 5): number | null {
  const startTime = new Date(item.start_time)
  const notifyTime = new Date(startTime.getTime() - minutesBefore * 60 * 1000)
  const now = new Date()

  if (notifyTime <= now) {
    return null // Already passed
  }

  const delay = notifyTime.getTime() - now.getTime()

  const timeoutId = window.setTimeout(() => {
    showNotification(item)
  }, delay)

  return timeoutId
}

export function showNotification(item: ScheduleItem): void {
  if (Notification.permission !== 'granted') {
    return
  }

  const icons: Record<string, string> = {
    sleep: '😴',
    wake: '⏰',
    light_seek: '☀️',
    light_avoid: '🕶️',
    caffeine_ok: '☕',
    caffeine_avoid: '🚫',
    meal: '🍽️',
    melatonin: '💊',
  }

  const icon = icons[item.item_type] || '📌'

  new Notification(`${icon} JetLagBuster`, {
    body: item.title,
    icon: '/favicon.svg',
    tag: `jetlagbuster-${item.id}`,
    requireInteraction: true,
  })
}

export function cancelScheduledNotification(timeoutId: number): void {
  window.clearTimeout(timeoutId)
}

// Schedule all upcoming notifications for a trip
export function scheduleAllNotifications(items: ScheduleItem[]): number[] {
  const timeoutIds: number[] = []

  for (const item of items) {
    if (item.completed) continue

    const timeoutId = scheduleNotification(item)
    if (timeoutId !== null) {
      timeoutIds.push(timeoutId)
    }
  }

  return timeoutIds
}

// Cancel all scheduled notifications
export function cancelAllNotifications(timeoutIds: number[]): void {
  for (const id of timeoutIds) {
    cancelScheduledNotification(id)
  }
}
