from datetime import datetime, timedelta
from typing import List
import pytz
from ..models.trip import ScheduleItemType, TripPhase


class CircadianEngine:
    """
    Core engine for calculating jet lag mitigation schedules.
    Generates practical, realistic recommendations.
    """

    MAX_DAILY_SHIFT = 1.5  # hours
    MAX_FLIGHT_SLEEP = 5  # max realistic sleep on a plane (hours)
    MAX_AWAKE_STRETCH = 6  # max hours to stay awake without a break

    def calculate_schedule(
        self,
        origin_tz: str,
        destination_tz: str,
        departure_time: datetime,
        arrival_time: datetime,
    ) -> List[dict]:
        origin = pytz.timezone(origin_tz)
        destination = pytz.timezone(destination_tz)

        now_naive = datetime.utcnow()
        origin_local = origin.localize(now_naive)
        dest_local = destination.localize(now_naive)
        origin_offset = origin_local.utcoffset().total_seconds() / 3600
        dest_offset = dest_local.utcoffset().total_seconds() / 3600
        tz_diff = dest_offset - origin_offset

        direction = "eastward" if tz_diff > 0 else "westward"
        shift_hours = abs(tz_diff)
        days_to_adjust = min(int(shift_hours / self.MAX_DAILY_SHIFT) + 1, 3)

        schedule_items = []

        # Pre-flight
        schedule_items.extend(
            self._generate_pre_flight(departure_time, arrival_time, direction, origin_tz, destination_tz)
        )

        # In-flight
        schedule_items.extend(
            self._generate_in_flight(departure_time, arrival_time, direction, destination_tz)
        )

        # Post-flight
        schedule_items.extend(
            self._generate_post_flight(arrival_time, direction, destination_tz, days_to_adjust)
        )

        return schedule_items, tz_diff, direction

    def _generate_pre_flight(self, departure: datetime, arrival: datetime, direction: str, origin_tz: str, dest_tz: str) -> List[dict]:
        items = []
        origin = pytz.timezone(origin_tz)
        dest = pytz.timezone(dest_tz)

        day_before = (departure - timedelta(days=1)).astimezone(origin)

        # Calculate what time you'll need to be awake/asleep during the flight
        dest_time_at_dep = departure.astimezone(dest)
        dest_time_at_arr = arrival.astimezone(dest)

        if direction == "eastward":
            # Flying east = need to advance clock = sleep earlier before flight
            sleep_time = "10 PM"
            wake_time = "6 AM"
            items.append(self._create_item(
                ScheduleItemType.SLEEP,
                TripPhase.PRE_FLIGHT,
                day_before.replace(hour=7, minute=0),
                day_before.replace(hour=22, minute=0),
                "Night Before: Sleep Early",
                f"🎯 Goal: Shift your body clock forward\n\n😴 Go to bed by {sleep_time} (1-2 hrs earlier than usual)\n⏰ Wake up at {wake_time}\n☀️ Get bright morning light 7-9 AM\n🕶️ Avoid screens after 8 PM\n☕ No caffeine after 2 PM"
            ))
        else:
            # Flying west = need to delay clock = stay up later before flight
            # Calculate ideal sleep time based on flight timing
            sleep_time = "1 AM"
            wake_time = "9 AM"
            items.append(self._create_item(
                ScheduleItemType.WAKE,
                TripPhase.PRE_FLIGHT,
                day_before.replace(hour=18, minute=0),
                (day_before + timedelta(days=1)).replace(hour=1, minute=0),
                "Night Before: Stay Up Late",
                f"🎯 Goal: Shift your body clock back\n\n🌙 Stay up until {sleep_time} (2-3 hrs later than usual)\n⏰ Sleep in until {wake_time}\n🕶️ Avoid bright morning light\n☀️ Seek light in the evening 6-9 PM\n☕ Caffeine OK until 6 PM to help stay awake"
            ))

        return items

    def _generate_in_flight(self, departure: datetime, arrival: datetime, direction: str, dest_tz: str) -> List[dict]:
        items = []
        dest = pytz.timezone(dest_tz)
        flight_seconds = (arrival - departure).total_seconds()
        flight_hours = max(1, int(flight_seconds / 3600))

        dest_time_at_dep = departure.astimezone(dest)
        dest_time_at_arr = arrival.astimezone(dest)
        dep_hour = dest_time_at_dep.hour
        arr_hour = dest_time_at_arr.hour

        # Build a practical in-flight schedule
        # Key insight: you can't sleep 8+ hours on a plane, aim for 4-5 hours max

        desc_lines = [f"🛫 {flight_hours}h flight\n"]

        if flight_hours <= 6:
            # Short flight - simple advice
            if 22 <= dep_hour or dep_hour < 6 or 22 <= arr_hour or arr_hour < 6:
                desc_lines.append("😴 Try to sleep if you can - it's nighttime at destination")
                desc_lines.append("🎧 Use eye mask & earplugs")
            else:
                desc_lines.append("👀 Stay awake - it's daytime at destination")
                desc_lines.append("💡 Watch movies, stay active")
            desc_lines.append("\n💧 Stay hydrated")
        else:
            # Long flight - give phased advice
            desc_lines.append("📍 Destination time at takeoff: " + dest_time_at_dep.strftime("%I:%M %p"))
            desc_lines.append("📍 Destination time at landing: " + dest_time_at_arr.strftime("%I:%M %p"))
            desc_lines.append("")

            # Find the best sleep window (when it's night at destination)
            # But limit to realistic 4-5 hours
            hours_into_flight = 0

            # Calculate when night starts/ends at destination during flight
            current = departure
            sleep_start_hour = None
            sleep_end_hour = None

            for h in range(flight_hours):
                check_time = (departure + timedelta(hours=h)).astimezone(dest)
                hour = check_time.hour
                if (hour >= 22 or hour < 5) and sleep_start_hour is None:
                    sleep_start_hour = h
                elif sleep_start_hour is not None and 5 <= hour < 22 and sleep_end_hour is None:
                    sleep_end_hour = h

            if sleep_start_hour is not None:
                if sleep_end_hour is None:
                    sleep_end_hour = min(sleep_start_hour + self.MAX_FLIGHT_SLEEP, flight_hours)
                else:
                    # Cap sleep duration
                    sleep_end_hour = min(sleep_end_hour, sleep_start_hour + self.MAX_FLIGHT_SLEEP)

                # Build schedule
                if sleep_start_hour > 0:
                    awake_hours = sleep_start_hour
                    if awake_hours > self.MAX_AWAKE_STRETCH:
                        desc_lines.append(f"👀 First {self.MAX_AWAKE_STRETCH} hours: Stay awake, watch movies")
                        desc_lines.append(f"😴 Hours {self.MAX_AWAKE_STRETCH+1}-{sleep_start_hour}: Light rest/nap OK")
                    else:
                        desc_lines.append(f"👀 First {awake_hours} hours: Stay awake, eat, watch movies")

                sleep_duration = sleep_end_hour - sleep_start_hour
                dest_sleep_start = (departure + timedelta(hours=sleep_start_hour)).astimezone(dest)
                dest_sleep_end = (departure + timedelta(hours=sleep_end_hour)).astimezone(dest)
                desc_lines.append(f"😴 Hours {sleep_start_hour+1}-{sleep_end_hour}: SLEEP ({dest_sleep_start.strftime('%I%p')}-{dest_sleep_end.strftime('%I%p')} destination)")
                desc_lines.append(f"   🎧 Eye mask, earplugs, recline seat")

                if sleep_end_hour < flight_hours:
                    remaining = flight_hours - sleep_end_hour
                    desc_lines.append(f"👀 Last {remaining} hours: Wake up, eat breakfast, prepare for landing")
            else:
                # No good sleep window - it's daytime the whole flight
                if flight_hours > self.MAX_AWAKE_STRETCH:
                    desc_lines.append(f"👀 Stay awake as much as possible (it's daytime at destination)")
                    desc_lines.append(f"💡 If very tired, a 20-min power nap is OK")
                else:
                    desc_lines.append(f"👀 Stay awake - it's daytime at destination the whole flight")
                desc_lines.append("💡 Watch movies, walk around, stay active")

            desc_lines.append("")
            desc_lines.append("💧 Drink water every hour")
            desc_lines.append("☕ No caffeine in the last 6 hours of flight")
            desc_lines.append("🍽️ Eat meals according to destination time")

        items.append(self._create_item(
            ScheduleItemType.WAKE,
            TripPhase.IN_FLIGHT,
            departure,
            arrival,
            f"During Flight ({flight_hours}h)",
            "\n".join(desc_lines)
        ))

        return items

    def _generate_post_flight(self, arrival: datetime, direction: str, timezone: str, days: int) -> List[dict]:
        items = []
        tz = pytz.timezone(timezone)
        arrival_local = arrival.astimezone(tz)

        # Arrival day
        if arrival_local.hour < 18:
            end_time = arrival_local.replace(hour=22, minute=0)
            if end_time <= arrival_local:
                end_time = arrival_local + timedelta(hours=4)
            items.append(self._create_item(
                ScheduleItemType.WAKE,
                TripPhase.POST_FLIGHT,
                arrival_local,
                end_time,
                "Arrival Day: Push Through",
                f"🎯 You arrive at {arrival_local.strftime('%I:%M %p')} local time\n\n🚫 No napping! Stay awake until 10 PM\n☀️ Get outside in daylight immediately\n🚶 Walk around, stay active\n🍽️ Eat meals at local times\n☕ No caffeine after 2 PM"
            ))
        else:
            items.append(self._create_item(
                ScheduleItemType.SLEEP,
                TripPhase.POST_FLIGHT,
                arrival_local,
                (arrival_local + timedelta(days=1)).replace(hour=7, minute=0),
                "Arrival Day: Rest Soon",
                f"🎯 You arrive at {arrival_local.strftime('%I:%M %p')} local time\n\n😴 Go to bed by 11 PM local\n🌙 Keep room dark and cool\n📱 No screens 1 hour before bed\n⏰ Set alarm for 7 AM - don't oversleep!"
            ))

        return items

    def _create_item(
        self,
        item_type: ScheduleItemType,
        phase: TripPhase,
        start_time: datetime,
        end_time: datetime,
        title: str,
        description: str,
    ) -> dict:
        return {
            "item_type": item_type,
            "phase": phase,
            "start_time": start_time,
            "end_time": end_time,
            "title": title,
            "description": description,
        }
