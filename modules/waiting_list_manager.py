"""
Waiting List Manager Module
Maintains one custom FIFO Queue instance (dsa.queue.Queue) per event ID.
Persists all queues cleanly to data/waiting_lists.json in front -> rear order.
"""

from dsa.queue import Queue
from utils.storage import load_json, save_json


class WaitingListManager:
    """Manages FIFO event waiting queues using custom Queue objects."""

    def __init__(self):
        self.queues = {}
        self.reload()

    def reload(self):
        """Load waiting queues from waiting_lists.json into Queue instances."""
        raw = load_json("waiting_lists", default={})
        self.queues = {}
        if isinstance(raw, dict):
            for event_id, entries in raw.items():
                if isinstance(entries, list) and entries:
                    self.queues[event_id] = Queue.from_list(entries)

    def save(self):
        """Serialize every active Queue (front -> rear) to waiting_lists.json."""
        serialized = {}
        for event_id, queue in self.queues.items():
            if not queue.is_empty():
                serialized[event_id] = queue.to_list()
        save_json("waiting_lists", serialized)

    def get_queue(self, event_id):
        """Return the custom Queue instance for an event (creating if absent)."""
        if event_id not in self.queues:
            self.queues[event_id] = Queue()
        return self.queues[event_id]

    def enqueue_student(self, event_id, entry):
        """Enqueue a student at the rear of an event's FIFO queue.

        Returns the student's 1-based queue position.
        """
        queue = self.get_queue(event_id)
        queue.enqueue(dict(entry))
        position = queue.size()
        self.save()
        return position

    def dequeue_next(self, event_id):
        """Dequeue and return the front student from an event's FIFO queue."""
        if event_id not in self.queues:
            return None
        queue = self.queues[event_id]
        if queue.is_empty():
            return None
        next_student = queue.dequeue()
        self.save()
        return next_student

    def peek_next(self, event_id):
        """Inspect the front student without removing them."""
        if event_id not in self.queues:
            return None
        return self.queues[event_id].peek()

    def remove_entry(self, event_id, student_id=None, registration_id=None):
        """Remove a specific waiting student while preserving FIFO order."""
        if event_id not in self.queues:
            return None

        queue = self.queues[event_id]

        def matches(item):
            if registration_id and item.get("registration_id") == registration_id:
                return True
            if student_id and str(item.get("student_id", "")).upper() == str(student_id).upper():
                return True
            return False

        removed = queue.remove_matching(matches)
        if removed is not None:
            self.save()
        return removed

    def remove_event_queue(self, event_id):
        """Delete and return an event's entire waiting queue list (for event delete/undo)."""
        if event_id in self.queues:
            entries = self.queues.pop(event_id).to_list()
            self.save()
            return entries
        return []

    def restore_queue(self, event_id, entries):
        """Restore a Queue from a saved list of entries."""
        if entries:
            self.queues[event_id] = Queue.from_list(entries)
            self.save()

    def get_position(self, event_id, student_id):
        """Return 1-based FIFO position of student_id in event's queue, or None."""
        if event_id not in self.queues:
            return None
        target = str(student_id or "").upper()
        return self.queues[event_id].find_position(
            lambda item: str(item.get("student_id", "")).upper() == target
        )

    def get_queue_size(self, event_id):
        """Return waiting count for a single event."""
        if event_id not in self.queues:
            return 0
        return self.queues[event_id].size()

    def get_total_waiting_count(self):
        """Return total number of waiting students across all events."""
        total = 0
        for queue in self.queues.values():
            total += queue.size()
        return total

    def get_event_waiting_list(self, event_id):
        """Return waiting entries for one event annotated with FIFO position."""
        if event_id not in self.queues:
            return []
        entries = []
        for pos, item in enumerate(self.queues[event_id].display(), start=1):
            row = dict(item)
            row["position"] = pos
            entries.append(row)
        return entries

    def get_all_waiting_entries(self, event_filter=""):
        """Return flattened waiting list rows across all events (optionally filtered)."""
        rows = []
        for event_id, queue in self.queues.items():
            if event_filter and event_id != event_filter:
                continue
            for pos, item in enumerate(queue.display(), start=1):
                row = dict(item)
                row["position"] = pos
                rows.append(row)
        return rows

    def get_queues_grouped(self, events_map=None):
        """Return structured per-event queue visuals for Waiting List & DSA Lab."""
        groups = []
        for event_id, queue in self.queues.items():
            if queue.is_empty():
                continue
            event_info = (events_map or {}).get(event_id, {})
            entries = self.get_event_waiting_list(event_id)
            groups.append({
                "event_id": event_id,
                "event_name": event_info.get("event_name", entries[0].get("event_name", event_id)),
                "max_capacity": event_info.get("max_capacity", 0),
                "size": queue.size(),
                "front_student": entries[0]["student_name"] if entries else None,
                "entries": entries,
            })
        return groups

    def get_stats(self):
        """Return summary statistics across all FIFO waiting queues."""
        events_with_queue = 0
        total_waiting = 0
        largest_queue_event = None
        largest_queue_size = 0

        for event_id, queue in self.queues.items():
            sz = queue.size()
            if sz > 0:
                events_with_queue += 1
                total_waiting += sz
                if sz > largest_queue_size:
                    largest_queue_size = sz
                    front = queue.peek()
                    largest_queue_event = front.get("event_name", event_id) if front else event_id

        return {
            "total_waiting": total_waiting,
            "events_with_queue": events_with_queue,
            "largest_queue_event": largest_queue_event or "None",
            "largest_queue_size": largest_queue_size,
        }
