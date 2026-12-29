"""
Custom Queue Implementation (FIFO - First In, First Out)
Used in EventFlow to manage event registration waiting lists.

Implemented manually using linked nodes (QueueNode) with front and rear
pointers — NOT backed by a Python list.
"""


class QueueNode:
    """Represents a single element in the Queue."""

    def __init__(self, data):
        self.data = data
        self.next = None


class Queue:
    """Pointer-based FIFO Queue supporting O(1) enqueue, dequeue, and peek."""

    def __init__(self):
        self.front = None
        self.rear = None
        self._size = 0

    def is_empty(self):
        """Return True if the queue has no elements."""
        return self.front is None

    def size(self):
        """Return the number of elements currently in the queue."""
        return self._size

    def enqueue(self, item):
        """Add an item to the rear of the queue (O(1))."""
        new_node = QueueNode(item)
        if self.rear is None:
            self.front = new_node
            self.rear = new_node
        else:
            self.rear.next = new_node
            self.rear = new_node
        self._size += 1
        return item

    def dequeue(self):
        """Remove and return the item at the front of the queue (O(1)).

        Returns None if the queue is empty.
        """
        if self.is_empty():
            return None
        removed_node = self.front
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self._size -= 1
        return removed_node.data

    def peek(self):
        """Return the front item without removing it, or None if empty."""
        if self.is_empty():
            return None
        return self.front.data

    def display(self):
        """Traverse from front to rear and return items in FIFO order."""
        items = []
        current = self.front
        while current is not None:
            items.append(current.data)
            current = current.next
        return items

    def clear(self):
        """Remove all elements from the queue."""
        self.front = None
        self.rear = None
        self._size = 0

    def remove_matching(self, predicate):
        """Remove the first node matching predicate while preserving FIFO order.

        Uses a temporary Queue so all operations follow Queue semantics.
        Returns the removed item, or None if no match is found.
        """
        temp_queue = Queue()
        removed = None

        while not self.is_empty():
            item = self.dequeue()
            if removed is None and predicate(item):
                removed = item
            else:
                temp_queue.enqueue(item)

        while not temp_queue.is_empty():
            self.enqueue(temp_queue.dequeue())

        return removed

    def find_position(self, predicate):
        """Return the 1-based FIFO position of the first matching item, or None."""
        current = self.front
        position = 1
        while current is not None:
            if predicate(current.data):
                return position
            current = current.next
            position += 1
        return None

    def to_list(self):
        """Serialize queue contents (front -> rear) for JSON persistence."""
        return self.display()

    @classmethod
    def from_list(cls, items):
        """Restore a Queue from a front-to-rear ordered iterable."""
        queue = cls()
        if items:
            for item in items:
                queue.enqueue(item)
        return queue

    def __repr__(self):
        return f"Queue(size={self._size}, front={self.peek()})"
