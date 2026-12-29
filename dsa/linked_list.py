"""
Custom Singly Linked List Implementation
Used in EventFlow to dynamically store and manage event records.

Each EventNode holds the core event fields required by the specification
plus the full event record dictionary and a next pointer.
"""


class EventNode:
    """Node representing a single event in the Singly Linked List."""

    def __init__(self, event_data):
        self.event_id = event_data.get("event_id", "")
        self.event_name = event_data.get("event_name", "")
        self.event_date = event_data.get("event_date", "")
        self.event_category = event_data.get("event_category", "")
        self.max_capacity = int(event_data.get("max_capacity", 0))
        self.data = dict(event_data)
        self.next = None

    def sync_fields(self, updated_data):
        """Update node attributes from an updated event dictionary."""
        self.data.update(updated_data)
        self.event_id = self.data.get("event_id", self.event_id)
        self.event_name = self.data.get("event_name", self.event_name)
        self.event_date = self.data.get("event_date", self.event_date)
        self.event_category = self.data.get("event_category", self.event_category)
        self.max_capacity = int(self.data.get("max_capacity", self.max_capacity))

    def to_summary(self):
        """Return a concise node summary including its next pointer target."""
        return {
            "event_id": self.event_id,
            "event_name": self.event_name,
            "event_date": self.event_date,
            "event_category": self.event_category,
            "max_capacity": self.max_capacity,
            "status": self.data.get("status", "Upcoming"),
            "next_id": self.next.event_id if self.next is not None else None,
        }


class LinkedList:
    """Custom Singly Linked List for dynamic Event record management."""

    def __init__(self):
        self.head = None
        self._size = 0

    def is_empty(self):
        """Return True if the linked list contains no nodes."""
        return self.head is None

    def size(self):
        """Return the number of nodes in the linked list."""
        return self._size

    def insert_at_beginning(self, event_data):
        """Insert a new EventNode at HEAD (O(1))."""
        new_node = EventNode(event_data)
        new_node.next = self.head
        self.head = new_node
        self._size += 1
        return new_node.data

    def insert_at_end(self, event_data):
        """Insert a new EventNode at the tail of the list (O(n))."""
        new_node = EventNode(event_data)
        if self.head is None:
            self.head = new_node
        else:
            current = self.head
            while current.next is not None:
                current = current.next
            current.next = new_node
        self._size += 1
        return new_node.data

    def insert_at_position(self, event_data, position):
        """Insert a new EventNode at a 0-based position.

        Positions <= 0 insert at HEAD; positions >= size insert at the tail.
        """
        if position <= 0 or self.head is None:
            return self.insert_at_beginning(event_data)
        if position >= self._size:
            return self.insert_at_end(event_data)

        new_node = EventNode(event_data)
        current = self.head
        index = 0
        while current.next is not None and index < position - 1:
            current = current.next
            index += 1

        new_node.next = current.next
        current.next = new_node
        self._size += 1
        return new_node.data

    def delete_by_id(self, event_id):
        """Delete the node matching event_id and return (deleted_data, position).

        Returns (None, -1) if not found.
        """
        if self.head is None:
            return None, -1

        target_id = str(event_id).strip().lower()

        if str(self.head.event_id).strip().lower() == target_id:
            deleted = self.head.data
            self.head = self.head.next
            self._size -= 1
            return deleted, 0

        previous = self.head
        current = self.head.next
        position = 1

        while current is not None:
            if str(current.event_id).strip().lower() == target_id:
                previous.next = current.next
                self._size -= 1
                return current.data, position
            previous = current
            current = current.next
            position += 1

        return None, -1

    def search_by_id(self, event_id):
        """Linearly traverse nodes to find event_id. Return event dict or None."""
        target_id = str(event_id).strip().lower()
        current = self.head
        while current is not None:
            if str(current.event_id).strip().lower() == target_id:
                return dict(current.data)
            current = current.next
        return None

    def search_with_trace(self, event_id):
        """Search by ID while recording every visited node (for DSA Visualizer)."""
        target_id = str(event_id).strip().lower()
        visited = []
        current = self.head
        position = 0
        while current is not None:
            matched = str(current.event_id).strip().lower() == target_id
            visited.append({
                "position": position,
                "event_id": current.event_id,
                "event_name": current.event_name,
                "matched": matched,
            })
            if matched:
                return dict(current.data), visited, position
            current = current.next
            position += 1
        return None, visited, -1

    def update_event(self, event_id, updated_data):
        """Update the node matching event_id in place. Return updated dict or None."""
        target_id = str(event_id).strip().lower()
        current = self.head
        while current is not None:
            if str(current.event_id).strip().lower() == target_id:
                current.sync_fields(updated_data)
                return dict(current.data)
            current = current.next
        return None

    def display(self):
        """Traverse from HEAD to NULL and return a list of event dictionaries."""
        events = []
        current = self.head
        while current is not None:
            events.append(dict(current.data))
            current = current.next
        return events

    def get_nodes_summary(self):
        """Return node metadata including next pointer references for visualization."""
        summaries = []
        current = self.head
        index = 0
        while current is not None:
            summary = current.to_summary()
            summary["index"] = index
            summaries.append(summary)
            current = current.next
            index += 1
        return summaries

    def clear(self):
        """Clear all nodes from the linked list."""
        self.head = None
        self._size = 0

    def to_list(self):
        """Serialize nodes (HEAD -> tail) for JSON persistence."""
        return self.display()

    @classmethod
    def from_list(cls, events):
        """Rebuild the Linked List from an ordered iterable of event dicts."""
        linked_list = cls()
        if events:
            for event in events:
                linked_list.insert_at_end(event)
        return linked_list

    def __repr__(self):
        ids = []
        current = self.head
        while current is not None:
            ids.append(str(current.event_id))
            current = current.next
        chain = " -> ".join(ids) if ids else "EMPTY"
        return f"LinkedList(HEAD -> {chain} -> NULL)"
