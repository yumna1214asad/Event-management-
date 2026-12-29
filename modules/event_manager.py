"""
Event Management Module
Uses the custom Singly Linked List (dsa.linked_list.LinkedList) as the
actual in-memory record store for all university events, synchronized
with data/events.json.
"""

from datetime import datetime
from dsa.linked_list import LinkedList
from dsa.bubble_sort import bubble_sort_events
from utils.storage import load_json, save_json

EVENT_CATEGORIES = [
    "Technology",
    "Sports",
    "Education",
    "Entertainment",
    "Workshops",
    "Seminars",
    "Cultural Events",
]

EVENT_STATUSES = [
    "Upcoming",
    "Ongoing",
    "Completed",
    "Cancelled",
]


class EventManager:
    """Manages event CRUD, search, filtering, and Linked List operations."""

    def __init__(self):
        self.linked_list = LinkedList()
        self.reload()

    def reload(self):
        """Load events from JSON into the custom Singly Linked List."""
        raw_events = load_json("events", default=[])
        self.linked_list = LinkedList.from_list(raw_events)

    def save(self):
        """Persist the Linked List contents (HEAD -> NULL) to events.json."""
        save_json("events", self.linked_list.to_list())

    def generate_event_id(self):
        """Generate the next unique Event ID (e.g., EVT-109)."""
        max_num = 100
        for event in self.linked_list.display():
            eid = str(event.get("event_id", ""))
            parts = eid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                num = int(parts[1])
                if num > max_num:
                    max_num = num
        return f"EVT-{max_num + 1}"

    def _validate_event_fields(self, data, is_update=False):
        """Validate required event fields and return (clean_dict, error_msg)."""
        event_name = str(data.get("event_name", "")).strip()
        category = str(data.get("event_category", "")).strip()
        description = str(data.get("description", "")).strip()
        event_date = str(data.get("event_date", "")).strip()
        event_time = str(data.get("event_time", "")).strip()
        location = str(data.get("location", "")).strip()
        deadline = str(data.get("registration_deadline", "")).strip()
        status = str(data.get("status", "Upcoming")).strip()

        if not event_name:
            return None, "Event name is required."
        if category not in EVENT_CATEGORIES:
            return None, f"Invalid category. Choose from: {', '.join(EVENT_CATEGORIES)}."
        if not description:
            return None, "Event description is required."
        if not event_date:
            return None, "Event date is required."
        if not event_time:
            return None, "Event time is required."
        if not location:
            return None, "Event location is required."
        if not deadline:
            return None, "Registration deadline is required."
        if status not in EVENT_STATUSES:
            return None, f"Invalid status. Choose from: {', '.join(EVENT_STATUSES)}."

        try:
            max_capacity = int(data.get("max_capacity", 0))
        except (TypeError, ValueError):
            return None, "Maximum participants must be a valid whole number."

        if max_capacity <= 0:
            return None, "Maximum participants must be greater than zero."

        if deadline > event_date:
            return None, "Registration deadline cannot be after the event date."

        cleaned = {
            "event_name": event_name,
            "event_category": category,
            "description": description,
            "event_date": event_date,
            "event_time": event_time,
            "location": location,
            "max_capacity": max_capacity,
            "registration_deadline": deadline,
            "status": status,
        }
        return cleaned, None

    def create_event(self, data, insert_mode="end", position=None):
        """Validate and insert a new event into the Linked List."""
        cleaned, error = self._validate_event_fields(data)
        if error:
            return None, error

        event_id = str(data.get("event_id", "")).strip()
        if not event_id:
            event_id = self.generate_event_id()
        elif self.linked_list.search_by_id(event_id) is not None:
            return None, f"Event ID '{event_id}' already exists."

        cleaned["event_id"] = event_id
        cleaned["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if insert_mode == "beginning":
            self.linked_list.insert_at_beginning(cleaned)
        elif insert_mode == "position" and position is not None:
            try:
                pos = int(position)
            except (TypeError, ValueError):
                pos = self.linked_list.size()
            self.linked_list.insert_at_position(cleaned, pos)
        else:
            self.linked_list.insert_at_end(cleaned)

        self.save()
        return cleaned, None

    def get_all_events(self):
        """Return all events by traversing the Linked List (HEAD -> NULL)."""
        return self.linked_list.display()

    def get_event_by_id(self, event_id):
        """Search the Linked List for event_id."""
        return self.linked_list.search_by_id(event_id)

    def update_event(self, event_id, data, confirmed_count=0):
        """Update an existing event node inside the Linked List."""
        existing = self.linked_list.search_by_id(event_id)
        if existing is None:
            return None, f"Event '{event_id}' was not found."

        cleaned, error = self._validate_event_fields(data, is_update=True)
        if error:
            return None, error

        if cleaned["max_capacity"] < confirmed_count:
            return None, (
                f"Cannot reduce capacity to {cleaned['max_capacity']}: "
                f"{confirmed_count} students are already confirmed."
            )

        cleaned["event_id"] = existing["event_id"]
        cleaned["created_at"] = existing.get("created_at", "")
        updated = self.linked_list.update_event(event_id, cleaned)
        self.save()
        return updated, None

    def delete_event(self, event_id):
        """Delete an event node from the Linked List by ID.

        Returns (deleted_event, position) or (None, -1) if not found.
        """
        deleted, position = self.linked_list.delete_by_id(event_id)
        if deleted is not None:
            self.save()
        return deleted, position

    def restore_event(self, event_data, position=None):
        """Safely restore a deleted event node back into the Linked List."""
        event_id = event_data.get("event_id")
        if self.linked_list.search_by_id(event_id) is not None:
            return False, f"Cannot restore '{event_id}': an event with that ID already exists."

        if position is not None and isinstance(position, int) and position >= 0:
            self.linked_list.insert_at_position(event_data, position)
        else:
            self.linked_list.insert_at_end(event_data)
        self.save()
        return True, None

    def search_and_filter(self, query="", category="", status="", event_date=""):
        """Filter Linked List event records by search text, category, status, and date."""
        q = str(query or "").strip().lower()
        cat = str(category or "").strip()
        st = str(status or "").strip()
        dt = str(event_date or "").strip()

        results = []
        for event in self.linked_list.display():
            if q:
                haystack = " ".join([
                    str(event.get("event_id", "")),
                    str(event.get("event_name", "")),
                    str(event.get("event_category", "")),
                    str(event.get("location", "")),
                ]).lower()
                if q not in haystack:
                    continue
            if cat and event.get("event_category") != cat:
                continue
            if st and event.get("status") != st:
                continue
            if dt and event.get("event_date") != dt:
                continue
            results.append(event)
        return results

    def sort_events(self, events, sort_by="name", order="asc", registration_counts=None, record_steps=False):
        """Sort events strictly using the custom Bubble Sort implementation."""
        return bubble_sort_events(
            events,
            sort_by=sort_by,
            order=order,
            registration_counts=registration_counts,
            record_steps=record_steps,
        )

    def get_linked_list_nodes(self):
        """Return structured node summaries including next pointers."""
        return self.linked_list.get_nodes_summary()

    def get_linked_list_size(self):
        """Return the number of event nodes currently in the Linked List."""
        return self.linked_list.size()
