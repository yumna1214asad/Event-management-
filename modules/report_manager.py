"""
Reports & Dashboard Analytics Module
Dynamically calculates all KPIs, popularity metrics, alerts, and reports
from live application data — zero hardcoded values.
"""

from dsa.bubble_sort import bubble_sort_events, bubble_sort


class ReportManager:
    """Computes dashboard statistics, notifications, and analytics tables."""

    def __init__(self, event_manager, student_manager, registration_manager, waiting_list_manager):
        self.event_manager = event_manager
        self.student_manager = student_manager
        self.registration_manager = registration_manager
        self.waiting_list_manager = waiting_list_manager

    def get_dashboard_stats(self):
        """Calculate all six dynamic dashboard KPI cards + extra metadata."""
        events = self.event_manager.get_all_events()
        students = self.student_manager.get_all_students()
        registrations = self.registration_manager.get_all_registrations()

        upcoming_events = 0
        available_seats = 0
        fully_booked = 0

        for event in events:
            status = event.get("status")
            seat_info = self.registration_manager.get_event_seat_info(event)
            if status == "Upcoming":
                upcoming_events += 1
            if status in ("Upcoming", "Ongoing"):
                available_seats += seat_info["available"]
                if seat_info["is_full"]:
                    fully_booked += 1

        pending_waiting = sum(1 for r in registrations if r.get("status") == "Waiting")
        confirmed_total = sum(1 for r in registrations if r.get("status") == "Confirmed")
        waiting_queue_total = self.waiting_list_manager.get_total_waiting_count()

        return {
            "total_events": len(events),
            "total_students": len(students),
            "confirmed_registrations": confirmed_total,
            "upcoming_events": upcoming_events,
            "pending_registrations": pending_waiting,
            "available_seats": available_seats,
            "waiting_list_students": waiting_queue_total,
            "fully_booked_events": fully_booked,
        }

    def get_notifications(self):
        """Generate real dynamic alerts for the topbar notifications menu."""
        notifications = []
        events = self.event_manager.get_all_events()

        for event in events:
            seat = self.registration_manager.get_event_seat_info(event)
            if seat["waiting"] > 0:
                notifications.append({
                    "type": "warning",
                    "title": f"{event['event_name']} has {seat['waiting']} waiting",
                    "subtitle": f"Queue active ({seat['confirmed']}/{seat['capacity']} seats filled)",
                    "url": f"/waiting-list?event_id={event['event_id']}",
                })
            elif seat["is_full"] and event.get("status") in ("Upcoming", "Ongoing"):
                notifications.append({
                    "type": "info",
                    "title": f"{event['event_name']} is fully booked",
                    "subtitle": f"{seat['confirmed']}/{seat['capacity']} confirmed seats",
                    "url": f"/events/{event['event_id']}",
                })

        return notifications[:6]

    def get_event_popularity_list(self):
        """Return events ordered by confirmed registrations (via Bubble Sort)."""
        events = self.event_manager.get_all_events()
        counts = self.registration_manager.get_confirmed_counts_map()
        sorted_result = bubble_sort_events(events, sort_by="registrations", order="desc", registration_counts=counts)
        popularity = []
        max_count = 0
        for ev in sorted_result["sorted_items"]:
            c = counts.get(ev["event_id"], 0)
            if c > max_count:
                max_count = c

        for ev in sorted_result["sorted_items"]:
            seat = self.registration_manager.get_event_seat_info(ev)
            bar_pct = int(round((seat["confirmed"] / max_count) * 100)) if max_count > 0 else 0
            popularity.append({
                "event_id": ev["event_id"],
                "event_name": ev["event_name"],
                "event_category": ev["event_category"],
                "status": ev["status"],
                "confirmed": seat["confirmed"],
                "waiting": seat["waiting"],
                "cancelled": seat["cancelled"],
                "capacity": seat["capacity"],
                "available": seat["available"],
                "fill_percent": seat["fill_percent"],
                "bar_percent": bar_pct,
                "is_full": seat["is_full"],
            })
        return popularity

    def get_full_reports(self):
        """Build complete analytics payload for the Reports page."""
        events = self.event_manager.get_all_events()
        students = self.student_manager.get_all_students()
        registrations = self.registration_manager.get_all_registrations()
        popularity = self.get_event_popularity_list()
        waitlist_stats = self.waiting_list_manager.get_stats()

        total_confirmed = sum(1 for r in registrations if r.get("status") == "Confirmed")
        total_cancelled = sum(1 for r in registrations if r.get("status") == "Cancelled")
        events_with_seats = sum(
            1 for p in popularity if p["available"] > 0 and p["status"] in ("Upcoming", "Ongoing")
        )
        fully_booked = sum(
            1 for p in popularity if p["is_full"] and p["status"] in ("Upcoming", "Ongoing")
        )

        most_popular = popularity[0] if popularity and popularity[0]["confirmed"] > 0 else None

        # Student Participation Report (sorted via Bubble Sort descending by total participations)
        student_rows = []
        for stu in students:
            stu_regs = self.registration_manager.get_student_registrations(stu["student_id"])
            confirmed = sum(1 for r in stu_regs if r.get("status") == "Confirmed")
            waiting = sum(1 for r in stu_regs if r.get("status") == "Waiting")
            cancelled = sum(1 for r in stu_regs if r.get("status") == "Cancelled")
            student_rows.append({
                "student_id": stu["student_id"],
                "full_name": stu["full_name"],
                "department": stu["department"],
                "semester": stu["semester"],
                "confirmed": confirmed,
                "waiting": waiting,
                "cancelled": cancelled,
                "total_active": confirmed + waiting,
            })

        sorted_students = bubble_sort(
            student_rows,
            key_func=lambda row: (row["confirmed"], row["waiting"]),
            descending=True,
        )["sorted_items"]

        return {
            "summary": {
                "total_events": len(events),
                "total_participants": total_confirmed,
                "total_students": len(students),
                "most_popular_event": most_popular["event_name"] if most_popular else "N/A",
                "most_popular_count": most_popular["confirmed"] if most_popular else 0,
                "events_with_available_seats": events_with_seats,
                "fully_booked_events": fully_booked,
                "cancelled_registrations": total_cancelled,
                "total_waiting": waitlist_stats["total_waiting"],
                "events_with_queue": waitlist_stats["events_with_queue"],
            },
            "waitlist_stats": waitlist_stats,
            "event_participation": popularity,
            "student_participation": sorted_students,
            "popularity": popularity,
        }
