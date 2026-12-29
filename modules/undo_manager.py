"""
Undo Action Manager Module
Uses the custom LIFO Stack (dsa.stack.Stack) to track reversible actions
and perform strictly SAFE undo operations that never violate capacity,
duplicate-registration, or referential integrity rules.
"""

from datetime import datetime
from dsa.stack import Stack
from utils.storage import load_json, save_json


class UndoManager:
    """Manages reversible action history on a persistent custom LIFO Stack."""

    def __init__(
        self,
        event_manager,
        student_manager,
        registration_manager,
        waiting_list_manager,
        settings_provider=None,
    ):
        self.event_manager = event_manager
        self.student_manager = student_manager
        self.registration_manager = registration_manager
        self.waiting_list_manager = waiting_list_manager
        self.settings_provider = settings_provider or (lambda: {})
        self.stack = Stack(max_size=25)
        self.reload()

    def reload(self):
        """Load action history (top -> bottom) from action_history.json into Stack."""
        settings = self.settings_provider() or {}
        max_size = int(settings.get("max_undo_history", 25))
        raw = load_json("action_history", default=[])
        self.stack = Stack.from_list(raw, max_size=max_size)

    def save(self):
        """Serialize Stack (top -> bottom) to action_history.json."""
        save_json("action_history", self.stack.to_list())

    def _next_action_id(self):
        max_num = 0
        for item in self.stack.display():
            aid = str(item.get("action_id", ""))
            parts = aid.split("-")
            if len(parts) == 2 and parts[1].isdigit():
                num = int(parts[1])
                if num > max_num:
                    max_num = num
        return f"ACT-{max_num + 1:03d}"

    def record_action(self, action_type, description, payload=None):
        """Push a new reversible action onto the top of the LIFO Stack."""
        settings = self.settings_provider() or {}
        self.stack.max_size = int(settings.get("max_undo_history", 25))
        action = {
            "action_id": self._next_action_id(),
            "action_type": action_type,
            "description": description,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "payload": payload or {},
        }
        self.stack.push(action)
        self.save()
        return action

    def get_history(self):
        """Return stack contents ordered from TOP (most recent) to bottom."""
        return self.stack.display()

    def peek_last(self):
        """Peek at the most recent action without popping it."""
        return self.stack.peek()

    def size(self):
        """Return the number of actions currently stored on the Stack."""
        return self.stack.size()

    def discard_top(self):
        """Discard the top stack action without executing its reversal."""
        removed = self.stack.pop()
        if removed is not None:
            self.save()
        return removed

    def clear_history(self):
        """Clear all actions from the Undo Stack."""
        self.stack.clear()
        self.save()

    def undo_last_action(self):
        """Safely undo the action at the TOP of the Stack (LIFO).

        Inspects with peek() first and validates every safety constraint
        before popping and mutating application state.

        Returns (success: bool, message: str).
        """
        action = self.stack.peek()
        if action is None:
            return False, "No actions available to undo (Undo Stack is empty)."

        action_type = action.get("action_type", "")
        payload = action.get("payload", {})

        # ------------------------------------------------------------------
        # 1. Undo Confirmed Registration
        # ------------------------------------------------------------------
        if action_type == "REGISTRATION_CONFIRMED":
            reg_id = payload.get("registration_id")
            reg = self.registration_manager.get_registration_by_id(reg_id)
            if reg is None:
                return False, f"Cannot undo: registration {reg_id} no longer exists."
            if reg.get("status") != "Confirmed":
                return False, (
                    f"Cannot undo registration {reg_id}: its status is now "
                    f"'{reg.get('status')}' rather than 'Confirmed'."
                )
            self.registration_manager.remove_registration_permanently(reg_id)
            self.stack.pop()
            self.save()
            return True, f"Undid confirmed registration {reg_id} for {reg['student_name']}."

        # ------------------------------------------------------------------
        # 2. Undo Waiting Queue Registration
        # ------------------------------------------------------------------
        if action_type == "REGISTRATION_WAITING":
            reg_id = payload.get("registration_id")
            event_id = payload.get("event_id")
            reg = self.registration_manager.get_registration_by_id(reg_id)
            if reg is None:
                return False, f"Cannot undo: waiting registration {reg_id} no longer exists."
            if reg.get("status") != "Waiting":
                return False, (
                    f"Cannot undo waiting entry {reg_id}: student status changed to "
                    f"'{reg.get('status')}'."
                )
            self.waiting_list_manager.remove_entry(event_id, registration_id=reg_id)
            self.registration_manager.remove_registration_permanently(reg_id)
            self.stack.pop()
            self.save()
            return True, f"Undid waiting list entry {reg_id} for {reg['student_name']}."

        # ------------------------------------------------------------------
        # 3. Undo Registration Cancellation (strictly safe capacity check!)
        # ------------------------------------------------------------------
        if action_type == "REGISTRATION_CANCELLED":
            reg_id = payload.get("registration_id")
            event_id = payload.get("event_id")
            student_id = payload.get("student_id")
            previous_status = payload.get("previous_status", "Confirmed")
            promoted_reg_id = payload.get("promoted_registration_id")

            reg = self.registration_manager.get_registration_by_id(reg_id)
            if reg is None:
                return False, f"Cannot undo: registration {reg_id} was deleted."
            if reg.get("status") != "Cancelled":
                return False, f"Cannot undo: registration {reg_id} is no longer Cancelled."

            event = self.event_manager.get_event_by_id(event_id)
            if event is None:
                return False, f"Cannot undo: event {event_id} no longer exists."
            if event.get("status") in ("Cancelled", "Completed"):
                return False, f"Cannot undo: event '{event['event_name']}' is {event['status']}."
            if self.student_manager.get_student_by_id(student_id) is None:
                return False, f"Cannot undo: student {student_id} no longer exists."
            if self.registration_manager.has_active_registration(student_id, event_id):
                return False, (
                    f"Cannot undo cancellation: {reg['student_name']} already has "
                    f"another active registration for '{event['event_name']}'."
                )

            if previous_status == "Confirmed":
                confirmed_count = self.registration_manager.get_confirmed_count(event_id)
                capacity = int(event.get("max_capacity", 0))
                if confirmed_count >= capacity:
                    if promoted_reg_id:
                        return False, (
                            f"Cannot safely undo cancellation of {reg_id}: the seat was "
                            f"already assigned to promoted student ({promoted_reg_id}). "
                            f"Restoring it would exceed event capacity ({capacity})."
                        )
                    return False, (
                        f"Cannot safely undo cancellation of {reg_id}: "
                        f"'{event['event_name']}' is now at full capacity ({capacity}/{capacity})."
                    )
                for rec in self.registration_manager.registrations:
                    if rec.get("registration_id") == reg_id:
                        rec["status"] = "Confirmed"
                        rec.pop("cancelled_at", None)
                        break
                self.registration_manager.save()
                self.stack.pop()
                self.save()
                return True, f"Restored confirmed registration {reg_id} for {reg['student_name']}."

            # Was Waiting before cancellation
            for rec in self.registration_manager.registrations:
                if rec.get("registration_id") == reg_id:
                    rec["status"] = "Waiting"
                    rec.pop("cancelled_at", None)
                    break
            self.registration_manager.save()
            queue_entry = payload.get("queue_entry") or {
                "registration_id": reg_id,
                "student_id": reg["student_id"],
                "student_name": reg["student_name"],
                "email": reg.get("email", ""),
                "event_id": event_id,
                "event_name": event["event_name"],
                "queued_at": reg.get("registered_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                "status": "Waiting",
            }
            self.waiting_list_manager.enqueue_student(event_id, queue_entry)
            self.stack.pop()
            self.save()
            return True, f"Restored {reg['student_name']} back into the waiting queue for {event['event_name']}."

        # ------------------------------------------------------------------
        # 4. Undo Event Deletion
        # ------------------------------------------------------------------
        if action_type == "EVENT_DELETED":
            event_data = payload.get("event_data")
            position = payload.get("position")
            saved_regs = payload.get("registrations", [])
            saved_queue = payload.get("waiting_queue", [])

            if not event_data:
                return False, "Cannot undo event deletion: missing snapshot data."

            ok, error = self.event_manager.restore_event(event_data, position=position)
            if not ok:
                return False, error

            if saved_regs:
                self.registration_manager.restore_records(saved_regs)
            if saved_queue:
                self.waiting_list_manager.restore_queue(event_data["event_id"], saved_queue)

            self.stack.pop()
            self.save()
            return True, (
                f"Restored deleted event '{event_data['event_name']}' ({event_data['event_id']}) "
                f"back into the Linked List."
            )

        # ------------------------------------------------------------------
        # 5. Undo Event Creation
        # ------------------------------------------------------------------
        if action_type == "EVENT_CREATED":
            event_id = payload.get("event_id")
            event = self.event_manager.get_event_by_id(event_id)
            if event is None:
                return False, f"Cannot undo: event {event_id} no longer exists."
            active_regs = [
                r for r in self.registration_manager.get_event_registrations(event_id)
                if r.get("status") in ("Confirmed", "Waiting")
            ]
            if active_regs:
                return False, (
                    f"Cannot safely undo creation of '{event['event_name']}': "
                    f"{len(active_regs)} active registration(s) exist for this event."
                )
            self.event_manager.delete_event(event_id)
            self.stack.pop()
            self.save()
            return True, f"Undid event creation: removed '{event['event_name']}' ({event_id}) from the Linked List."

        # ------------------------------------------------------------------
        # 6. Undo Student Deletion
        # ------------------------------------------------------------------
        if action_type == "STUDENT_DELETED":
            student_data = payload.get("student_data")
            if not student_data:
                return False, "Cannot undo student deletion: missing snapshot data."
            ok, error = self.student_manager.restore_student(student_data)
            if not ok:
                return False, f"Cannot safely restore student: {error}"
            self.stack.pop()
            self.save()
            return True, (
                f"Restored deleted student '{student_data['full_name']}' "
                f"({student_data['student_id']})."
            )

        # ------------------------------------------------------------------
        # 7. Undo Waiting List Removal
        # ------------------------------------------------------------------
        if action_type == "WAITLIST_REMOVED":
            event_id = payload.get("event_id")
            reg_id = payload.get("registration_id")
            queue_entry = payload.get("queue_entry")
            event = self.event_manager.get_event_by_id(event_id)
            if event is None or not queue_entry:
                return False, "Cannot undo waiting list removal: event or entry no longer available."
            if self.registration_manager.has_active_registration(queue_entry["student_id"], event_id):
                return False, (
                    f"Cannot undo: {queue_entry['student_name']} is already registered or waiting "
                    f"for '{event['event_name']}'."
                )
            for rec in self.registration_manager.registrations:
                if rec.get("registration_id") == reg_id:
                    rec["status"] = "Waiting"
                    rec.pop("cancelled_at", None)
                    break
            self.registration_manager.save()
            self.waiting_list_manager.enqueue_student(event_id, queue_entry)
            self.stack.pop()
            self.save()
            return True, f"Restored {queue_entry['student_name']} to waiting queue for '{event['event_name']}'."

        return False, f"Action type '{action_type}' does not support automatic undo."
