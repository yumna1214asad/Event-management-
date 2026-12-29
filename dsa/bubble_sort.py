"""
Manual Bubble Sort Implementation
Strictly uses nested loops and adjacent swaps.
NO Python built-in sorting functions (sorted(), list.sort()) or external
sorting libraries are used anywhere in this module.
"""


def _copy_items(items):
    """Create a shallow copy of an iterable manually without modifying input."""
    copied = []
    for item in items:
        copied.append(item)
    return copied


def _should_swap(left_val, right_val, descending=False):
    """Determine if two adjacent values are out of order."""
    if descending:
        return left_val < right_val
    return left_val > right_val


def bubble_sort(items, key_func=None, descending=False, record_steps=False, label_func=None):
    """Perform Bubble Sort on items using nested loops.

    Args:
        items: Sequence of elements to sort.
        key_func: Optional function extracting the comparison key from an item.
        descending: False for ascending order, True for descending order.
        record_steps: If True, capture detailed pass and comparison traces.
        label_func: Optional function formatting an item for trace display.

    Returns:
        dict with keys: sorted_items, comparisons, swaps, passes, steps.
    """
    arr = _copy_items(items)
    n = len(arr)
    comparisons = 0
    swaps = 0
    passes = 0
    steps = []

    if n <= 1:
        if record_steps:
            snapshot = [label_func(x) if label_func else x for x in arr]
            steps.append({
                "pass_number": 0,
                "events": [{
                    "indices": [],
                    "action": "already_sorted",
                    "description": "List has 0 or 1 element; already sorted.",
                    "array": snapshot,
                }],
                "pass_swaps": 0,
                "snapshot": snapshot,
            })
        return {
            "sorted_items": arr,
            "comparisons": 0,
            "swaps": 0,
            "passes": 0,
            "steps": steps,
        }

    for i in range(n - 1):
        passes += 1
        pass_swaps = 0
        pass_events = []

        for j in range(n - 1 - i):
            left_item = arr[j]
            right_item = arr[j + 1]
            left_key = key_func(left_item) if key_func else left_item
            right_key = key_func(right_item) if key_func else right_item

            comparisons += 1
            swapped = False

            if _should_swap(left_key, right_key, descending=descending):
                # Swap adjacent elements directly
                temp = arr[j]
                arr[j] = arr[j + 1]
                arr[j + 1] = temp
                swaps += 1
                pass_swaps += 1
                swapped = True

            if record_steps:
                left_label = label_func(left_item) if label_func else left_item
                right_label = label_func(right_item) if label_func else right_item
                snapshot = [label_func(x) if label_func else x for x in arr]
                if swapped:
                    desc = f"Compared {left_label} and {right_label} → Swapped!"
                else:
                    desc = f"Compared {left_label} and {right_label} → Kept order."
                pass_events.append({
                    "indices": [j, j + 1],
                    "action": "swap" if swapped else "compare",
                    "left": left_label,
                    "right": right_label,
                    "description": desc,
                    "array": snapshot,
                })

        if record_steps:
            snapshot = [label_func(x) if label_func else x for x in arr]
            steps.append({
                "pass_number": passes,
                "events": pass_events,
                "pass_swaps": pass_swaps,
                "snapshot": snapshot,
                "sorted_tail_start": n - 1 - i,
            })

        # Early exit optimization: no swaps means the list is already sorted
        if pass_swaps == 0:
            break

    return {
        "sorted_items": arr,
        "comparisons": comparisons,
        "swaps": swaps,
        "passes": passes,
        "steps": steps,
    }


def bubble_sort_events(events, sort_by="name", order="asc", registration_counts=None, record_steps=False):
    """Sort event dictionaries using manual Bubble Sort.

    Supported sort_by values: 'name', 'date', 'registrations', 'id', 'capacity'.
    """
    descending = str(order).lower() == "desc"
    reg_counts = registration_counts or {}

    def key_func(event):
        if sort_by == "name":
            return str(event.get("event_name", "")).strip().lower()
        if sort_by == "date":
            return (
                str(event.get("event_date", "")),
                str(event.get("event_time", "")),
            )
        if sort_by == "registrations":
            return int(reg_counts.get(event.get("event_id"), 0))
        if sort_by == "capacity":
            return int(event.get("max_capacity", 0))
        return str(event.get("event_id", "")).strip().lower()

    def label_func(event):
        if sort_by == "registrations":
            count = int(reg_counts.get(event.get("event_id"), 0))
            return f"{event.get('event_id')} ({count})"
        if sort_by == "date":
            return f"{event.get('event_id')} ({event.get('event_date')})"
        return f"{event.get('event_name', event.get('event_id'))}"

    return bubble_sort(
        events,
        key_func=key_func,
        descending=descending,
        record_steps=record_steps,
        label_func=label_func,
    )


def bubble_sort_students(students, sort_by="name", order="asc", record_steps=False):
    """Sort student dictionaries using manual Bubble Sort.

    Supported sort_by values: 'name', 'id'.
    """
    descending = str(order).lower() == "desc"

    def key_func(student):
        if sort_by == "id":
            return str(student.get("student_id", "")).strip().lower()
        return str(student.get("full_name", "")).strip().lower()

    def label_func(student):
        if sort_by == "id":
            return str(student.get("student_id", ""))
        return str(student.get("full_name", ""))

    return bubble_sort(
        students,
        key_func=key_func,
        descending=descending,
        record_steps=record_steps,
        label_func=label_func,
    )


def bubble_sort_numbers(numbers, order="asc"):
    """Sort a list of numeric values with full step-by-step visualization trace."""
    descending = str(order).lower() == "desc"
    return bubble_sort(
        numbers,
        key_func=lambda x: x,
        descending=descending,
        record_steps=True,
        label_func=lambda x: x,
    )
