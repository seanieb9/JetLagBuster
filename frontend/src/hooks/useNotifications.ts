import { useState, useEffect, useCallback } from 'react'
import { ScheduleItem } from '../services/api'
import {
  requestNotificationPermission,
  scheduleAllNotifications,
  cancelAllNotifications,
} from '../services/notifications'

export function useNotifications(items: ScheduleItem[]) {
  const [enabled, setEnabled] = useState(false)
  const [permission, setPermission] = useState<NotificationPermission>('default')
  const [scheduledIds, setScheduledIds] = useState<number[]>([])

  useEffect(() => {
    if ('Notification' in window) {
      setPermission(Notification.permission)
      setEnabled(Notification.permission === 'granted')
    }
  }, [])

  const enableNotifications = useCallback(async () => {
    const granted = await requestNotificationPermission()
    setPermission(Notification.permission)
    setEnabled(granted)
    return granted
  }, [])

  useEffect(() => {
    if (!enabled || items.length === 0) return

    // Cancel previous scheduled notifications
    cancelAllNotifications(scheduledIds)

    // Schedule new notifications
    const upcomingItems = items.filter(item => !item.completed)
    const newIds = scheduleAllNotifications(upcomingItems)
    setScheduledIds(newIds)

    return () => {
      cancelAllNotifications(newIds)
    }
  }, [enabled, items])

  return {
    enabled,
    permission,
    enableNotifications,
  }
}
