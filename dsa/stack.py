"""
Custom Stack Implementation (LIFO - Last In, First Out)
Used in EventFlow for the Undo Last Action history system.

Implemented manually using linked nodes (StackNode) with a top pointer —
NOT backed by a Python list.
"""


class StackNode:
    """Represents a single element in the Stack."""

    def __init__(self, data):
        self.data = data
        self.next = None


class Stack:
    """Pointer-based LIFO Stack supporting O(1) push, pop, and peek."""

    def __init__(self, max_size=None):
        self.top = None
        self._size = 0
        self.max_size = max_size

    def is_empty(self):
        """Return True if the stack has no elements."""
        return self.top is None

    def size(self):
        """Return the number of elements currently in the stack."""
        return self._size

    def push(self, item):
        """Push an item onto the top of the stack (O(1)).

        If max_size is configured and exceeded, the oldest bottom element
        is dropped safely using a temporary Stack.
        """
        new_node = StackNode(item)
        new_node.next = self.top
        self.top = new_node
        self._size += 1

        if self.max_size is not None and self._size > self.max_size:
            self._trim_to_max()
        return item

    def _trim_to_max(self):
        """Keep only the most recent max_size items at the top."""
        temp = Stack()
        kept = 0
        while not self.is_empty() and kept < self.max_size:
            temp.push(self.pop())
            kept += 1
        self.clear()
        while not temp.is_empty():
            self.push(temp.pop())

    def pop(self):
        """Remove and return the top item (O(1)), or None if empty."""
        if self.is_empty():
            return None
        removed_node = self.top
        self.top = self.top.next
        self._size -= 1
        return removed_node.data

    def peek(self):
        """Return the top item without removing it, or None if empty."""
        if self.is_empty():
            return None
        return self.top.data

    def display(self):
        """Traverse from top to bottom and return items in LIFO order."""
        items = []
        current = self.top
        while current is not None:
            items.append(current.data)
            current = current.next
        return items

    def clear(self):
        """Remove all elements from the stack."""
        self.top = None
        self._size = 0

    def to_list(self):
        """Serialize stack contents (top -> bottom) for JSON persistence."""
        return self.display()

    @classmethod
    def from_list(cls, items, max_size=None):
        """Restore a Stack from a top-to-bottom ordered list.

        Iterates in reverse so that items[0] becomes the new TOP.
        """
        stack = cls(max_size=max_size)
        if items:
            # Push bottom element first so index 0 ends up at top
            index = len(items) - 1
            while index >= 0:
                stack.push(items[index])
                index -= 1
        return stack

    def __repr__(self):
        return f"Stack(size={self._size}, top={self.peek()})"
