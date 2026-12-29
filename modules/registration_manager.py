"""
Registration Management Module
Coordinates Events (Linked List), Students, and Waiting Lists (Queue) to
handle registrations, duplicate prevention, deadline validation, capacity
checks, cancellations, and automatic FIFO waiting list promotion.
"""

from datetime import datetime, date
from utils.storage import load_json, save_json


class RegistrationManager:
    """Enforces all event registration rules and manages waiting promotions."""

    def __init__(self, event_manager, student_manager, waiting_list_manager, settings_provider=None):
        self.event_manager = event_manager
        self.student_manager = student_manager
        self.waiting_list_manager = waiting_list_manager
        self.settings_provider = settings_provider or (lambda: {})
        self.registrations = []
        self.reload()

    def reload(self):
        """Load registrations from registrations.json."""
        self.registrations = load_json("registrations", default=[])

    def save(self):
        """Persist registrations to registrations.json."""
        save_json("registrations", self.registrations)

    def generate_registration_id(self):
        """Generate a unique Registration ID (e.g., REG-1018)."""
        max_num = 1000
        for reg in self.registrations:
            rid = str(reg.get("registration_id", ""))
            parts = rid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                num = int(parts[1])
                if num > max_num:
                    max_num = num
        return f"REG-{max_num + 1}"

    def get_all_registrations(self):
        """Return all registration records (most recent first without mutating store)."""
        return [dict(r) for r in reversed(self.registrations)]

    def get_registration_by_id(self, registration_id):
        """Find a single registration record by ID."""
        for reg in self.registrations:
            if reg.get("registration_id") == registration_id:
                return dict(reg)
        return None

    def get_confirmed_count(self, event_id):
        """Count active Confirmed registrations for an event."""
        count = 0
        for reg in self.registrations:
            if reg.get("event_id") == event_id and reg.get("status") == "Confirmed":
                count += 1
        return count

    def get_confirmed_counts_map(self):
        """Return dict mapping event_id -> confirmed registration count."""
        counts = {}
        for event in self.event_manager.get_all_events():
            counts[event["event_id"]] = 0
        for reg in self.registrations:
            if reg.get("status") == "Confirmed":
                eid = reg.get("event_id")
                counts[eid] = counts.get(eid, 0) + 1
        return counts

    def get_event_seat_info(self, event):
        """Compute accurate dynamic seat availability for an event."""
        event_id = event["event_id"]
        capacity = int(event.get("max_capacity", 0))
        confirmed = self.get_confirmed_count(event_id)
        waiting = self.waiting_list_manager.get_queue_size(event_id)
        cancelled = sum(
            1 for r in self.registrations
            if r.get("event_id") == event_id and r.get("status") == "Cancelled"
        )
        available = max(0, capacity - confirmed)
        fill_percent = int(round((confirmed / capacity) * 100)) if capacity > 0 else 0
        return {
            "capacity": capacity,
            "confirmed": confirmed,
            "waiting": waiting,
            "cancelled": cancelled,
            "available": available,
            "is_full": confirmed >= capacity,
            "fill_percent": min(100, fill_percent),
        }

    def get_event_registrations(self, event_id):
        """Return all registration records for a specific event."""
        return [
            dict(r) for r in self.registrations
            if r.get("event_id") == event_id
        ]

    def get_student_registrations(self, student_id):
        """Return all registration records for a specific student."""
        target = str(student_id or "").upper()
        return [
            dict(r) for r in self.registrations
            if str(r.get("student_id", "")).upper() == target
        ]

    def has_active_registration(self, student_id, event_id):
        """Return True if student already has Confirmed or Waiting status for event."""
        target = str(student_id or "").upper()
        for reg in self.registrations:
            if (
                str(reg.get("student_id", "")).upper() == target
                and reg.get("event_id") == event_id
                and reg.get("status") in ("Confirmed", "Waiting")
            ):
                return True
        return False

    def register_student(self, student_id, event_id, email_override=""):
        """Register a student for an event following all validation rules.

        Returns (result_dict, error_message).
        result_dict includes: registration, queue_position (if Waiting).
        """
        student = self.student_manager.get_student_by_id(student_id)
        if student is None:
            return None, f"Student ID '{student_id}' does not exist. Please add the student first."

        event = self.event_manager.get_event_by_id(event_id)
        if event is None:
            return None, f"Selected event '{event_id}' does not exist."

        if event.get("status") in ("Cancelled", "Completed"):
            return None, (
                f"Cannot register: '{event['event_name']}' is currently "
                f"{event['status']}."
            )

        settings = self.settings_provider() or {}
        if settings.get("enforce_registration_deadline", True):
            deadline_str = event.get("registration_deadline", "")
            if deadline_str:
                try:
                    deadline_date = datetime.strptime(deadline_str, "%Y-%m-%d").date()
                    if date.today() > deadline_date:
                        return None, (
                            f"Registration deadline ({deadline_str}) has passed for "
                            f"'{event['event_name']}'."
                        )
                except ValueError:
                    pass

        if self.has_active_registration(student["student_id"], event_id):
            return None, (
                f"{student['full_name']} ({student['student_id']}) is already "
                f"registered or on the waiting list for '{event['event_name']}'."
            )

        email = str(email_override or "").strip().lower() or student.get("email", "")
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        reg_id = self.generate_registration_id()
        confirmed_count = self.get_confirmed_count(event_id)
        max_capacity = int(event.get("max_capacity", 0))

        queue_position = None
        if confirmed_count < max_capacity:
            status = "Confirmed"
        else:
            status = "Waiting"

        record = {
            "registration_id": reg_id,
            "student_id": student["student_id"],
            "student_name": student["full_name"],
            "email": email,
            "event_id": event["event_id"],
            "event_name": event["event_name"],
            "registered_at": now_str,
            "status": status,
        }

        self.registrations.append(record)
        self.save()

        if status == "Waiting":
            queue_entry = {
                "registration_id": reg_id,
                "student_id": student["student_id"],
                "student_name": student["full_name"],
                "email": email,
                "event_id": event["event_id"],
                "event_name": event["event_name"],
                "queued_at": now_str,
                "status": "Waiting",
            }
            queue_position = self.waiting_list_manager.enqueue_student(event_id, queue_entry)

        return {
            "registration": dict(record),
            "queue_position": queue_position,
        }, None

    def promote_next_eligible(self, event_id, force_even_if_full=False):
        """Dequeue and promote the first eligible student from an event's FIFO queue."""
        event = self.event_manager.get_event_by_id(event_id)
        if event is None:
            return None, "Event not found."
        if event.get("status") in ("Cancelled", "Completed"):
            return None, f"Cannot promote into a {event['status']} event."

        if not force_even_if_full:
            confirmed = self.get_confirmed_count(event_id)
            if confirmed >= int(event.get("max_capacity", 0)):
                return None, "Event is currently at full capacity. Cancel a seat or increase capacity first."

        while True:
            candidate = self.waiting_list_manager.dequeue_next(event_id)
            if candidate is None:
                return None, "Waiting queue is empty."

            reg_id = candidate.get("registration_id")
            student_id = candidate.get("student_id")

            # Verify student still exists
            if self.student_manager.get_student_by_id(student_id) is None:
                continue

            # Locate matching Waiting registration record
            for reg in self.registrations:
                if reg.get("registration_id") == reg_id and reg.get("status") == "Waiting":
                    reg["status"] = "Confirmed"
                    reg["promoted_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self.save()
                    return dict(reg), None

    def auto_promote_for_available_seats(self, event_id):
        """Promote eligible waiting students while open seats remain (e.g., capacity increased)."""
        promoted_list = []
        event = self.event_manager.get_event_by_id(event_id)
        if not event or event.get("status") in ("Cancelled", "Completed"):
            return promoted_list

        while self.get_confirmed_count(event_id) < int(event.get("max_capacity", 0)):
            if self.waiting_list_manager.get_queue_size(event_id) == 0:
                break
            promoted, _ = self.promote_next_eligible(event_id)
            if promoted:
                promoted_list.append(promoted)
            else:
                break
        return promoted_list

    def cancel_registration(self, registration_id):
        """Cancel a Confirmed or Waiting registration.

        If Confirmed and auto-promote is enabled, automatically promotes the
        first eligible student from the event's FIFO waiting queue.
        """
        target = None
        for reg in self.registrations:
            if reg.get("registration_id") == registration_id:
                target = reg
                break

        if target is None:
            return None, f"Registration '{registration_id}' not found."

        previous_status = target.get("status")
        if previous_status == "Cancelled":
            return None, f"Registration '{registration_id}' is already cancelled."

        event_id = target["event_id"]
        removed_queue_entry = None
        promoted_record = None

        target["status"] = "Cancelled"
        target["cancelled_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if previous_status == "Waiting":
            removed_queue_entry = self.waiting_list_manager.remove_entry(
                event_id,
                registration_id=registration_id,
            )

        self.save()

        settings = self.settings_provider() or {}
        auto_promote = settings.get("auto_promote_waiting_list", True)

        if previous_status == "Confirmed" and auto_promote:
            promoted_record, _ = self.promote_next_eligible(event_id)

        return {
            "cancelled": dict(target),
            "previous_status": previous_status,
            "removed_queue_entry": removed_queue_entry,
            "promoted": promoted_record,
        }, None

    def remove_from_waiting_list(self, event_id, registration_id):
        """Remove a waiting student from the FIFO queue and mark registration Cancelled."""
        removed_entry = self.waiting_list_manager.remove_entry(
            event_id, registration_id=registration_id
        )
        if removed_entry is None:
            return None, "Student was not found in that event's waiting queue."

        for reg in self.registrations:
            if reg.get("registration_id") == registration_id and reg.get("status") == "Waiting":
                reg["status"] = "Cancelled"
                reg["cancelled_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.save()
                break

        return removed_entry, None

    def remove_records_for_event(self, event_id):
        """Detach and return all registrations for a deleted event (for Undo support)."""
        kept = []
        removed = []
        for reg in self.registrations:
            if reg.get("event_id") == event_id:
                removed.append(reg)
            else:
                kept.append(reg)
        self.registrations = kept
        self.save()
        return removed

    def restore_records(self, records):
        """Safely restore registration records that don't collide by ID."""
        existing_ids = {r.get("registration_id") for r in self.registrations}
        for record in records:
            if record.get("registration_id") not in existing_ids:
                self.registrations.append(record)
        self.save()

    def remove_registration_permanently(self, registration_id):
        """Delete a registration record completely (used by safe Undo of registration)."""
        for i, reg in enumerate(self.registrations):
            if reg.get("registration_id") == registration_id:
                removed = self.registrations.pop(i)
                self.save()
                return removed
        return None

    def search_and_filter(self, query="", status="", event_id=""):
        """Filter registrations by search text, status, and event ID."""
        q = str(query or "").strip().lower()
        st = str(status or "").strip()
        eid = str(event_id or "").strip()

        results = []
        for reg in reversed(self.registrations):
            if q:
                haystack = " ".join([
                    str(reg.get("registration_id", "")),
                    str(reg.get("student_id", "")),
                    str(reg.get("student_name", "")),
                    str(reg.get("event_id", "")),
                    str(reg.get("event_name", "")),
                ]).lower()
                if q not in haystack:
                    continue
            if st and reg.get("status") != st:
                continue
            if eid and reg.get("event_id") != eid:
                continue
            row = dict(reg)
            if row.get("status") == "Waiting":
                row["queue_position"] = self.waiting_list_manager.get_position(
                    row["event_id"], row["student_id"]
                )
            else:
                row["queue_position"] = None
            results.append(row)
        return results
