# EventFlow – Complete Project & DSA Explanation Guide

This document explains the **entire EventFlow – Smart Event Management System** in simple, structured language so you can understand every file, Data Structure, algorithm, function, Flask route, and prepare confidently for your **university viva / presentation**.

---

## 1. Project Architecture (How Everything Connects)

EventFlow uses a clean **3-Layer Architecture**:

```text
Frontend (HTML5 + CSS3 + Jinja2 Templates)
                ↓   (Form POST / GET Requests)
Backend Controller (app.py — Flask Routes)
                ↓   (Calls Manager Modules)
Business Logic Layer (modules/*.py)
                ↓   (Performs Real Operations on)
DSA Layer (dsa/queue.py, stack.py, linked_list.py, bubble_sort.py)
                ↓   (Persists Atomically via utils/storage.py)
JSON Storage (data/*.json)
```

### Why this design is great for a DSA project
- **Separation of concerns**: DSA classes live independently inside `dsa/`.
- **Real execution**: The UI never fakes Queue, Stack, Linked List, or Bubble Sort in JavaScript — every button sends a request to Flask, which executes the actual Python class and returns the updated state.
- **Persistence**: When Flask restarts, all Linked List nodes, Waiting Queues, Undo Stack actions, students, and registrations reload directly from JSON files.

---

## 2. Folder-by-Folder Overview

| Folder / File | Purpose |
| --- | --- |
| `app.py` | Main Flask web server with all routes (Dashboard, Events, Students, Registrations, Waiting List, Undo, DSA Lab, Reports, Settings). |
| `dsa/queue.py` | Custom node-based **FIFO Queue** for event waiting lists. |
| `dsa/stack.py` | Custom node-based **LIFO Stack** for safe Undo history. |
| `dsa/linked_list.py` | Custom **Singly Linked List** storing all event records dynamically. |
| `dsa/bubble_sort.py` | Manual nested-loop **Bubble Sort** (no `sorted()` or `.sort()`). |
| `modules/event_manager.py` | Connects Event CRUD, search, filter, and sorting to `LinkedList` & `bubble_sort_events`. |
| `modules/student_manager.py` | Student CRUD, duplicate prevention (ID & University Reg #), search, Bubble Sort. |
| `modules/waiting_list_manager.py` | Manages one custom `Queue` instance per event ID. |
| `modules/registration_manager.py` | Coordinates seat limits, duplicates, deadlines, waiting queue enqueue, and automatic FIFO promotion on cancellation. |
| `modules/undo_manager.py` | Connects reversible actions to `Stack` with strict safety validation before reversing. |
| `modules/report_manager.py` | Calculates dynamic dashboard KPIs, alerts, popularity bars, and participation reports. |
| `utils/storage.py` | Atomic JSON read/write utility, error recovery for empty/corrupt JSON, and sample data generator. |
| `templates/*.html` | Jinja2 HTML pages extending `base.html`. |
| `static/css/style.css` | Modern SaaS dashboard stylesheet (`#172554` Navy, `#2563EB` Royal Blue, `#F8FAFC` background). |
| `static/js/ui.js` | Minimal optional UI helpers only (mobile menu toggle, flash dismiss, confirm dialogs, dropdown preview). Zero DSA logic. |
| `data/*.json` | Persistent JSON storage (`events.json`, `students.json`, `registrations.json`, `waiting_lists.json`, `action_history.json`, `settings.json`, `dsa_lab_state.json`). |

---

## 3. Detailed Explanation of All 4 Data Structures & Algorithms

### A. Queue (FIFO – First In, First Out) — `dsa/queue.py`

**Real-world purpose in EventFlow:** Managing **event waiting lists** fairly.

**Internal structure:**
- Instead of using a Python `list`, EventFlow uses two custom classes:
  - `QueueNode(data)`: Stores one student waiting entry and a `next` pointer to the node behind it.
  - `Queue`: Maintains `self.front` (first student), `self.rear` (last student), and `self._size`.

```text
FRONT → [Student A] → [Student B] → [Student C] → REAR
```

**Functions & Time Complexity:**

| Function | What it does | Complexity |
| --- | --- | --- |
| `is_empty()` | Returns `True` if `self.front is None`. | `O(1)` |
| `size()` | Returns `self._size` (total waiting students). | `O(1)` |
| `enqueue(item)` | Creates a new `QueueNode` and attaches it at `self.rear`. If empty, both `front` and `rear` point to the new node. | `O(1)` |
| `dequeue()` | Removes and returns `self.front.data`, moving `front` to `front.next`. If queue becomes empty, resets `rear = None`. | `O(1)` |
| `peek()` | Returns `self.front.data` without removing it. | `O(1)` |
| `display()` | Traverses from `front` to `rear` and returns items in FIFO order for UI/JSON. | `O(n)` |
| `remove_matching(predicate)` | Removes a specific student while preserving FIFO order using a temporary `Queue` (so all mutations follow Queue rules). | `O(n)` |
| `find_position(predicate)` | Returns the 1-based waiting position of a student. | `O(n)` |
| `clear()` | Resets `front`, `rear`, and `_size`. | `O(1)` |
| `to_list()` / `from_list()` | Converts the queue to/from JSON (`front → rear` order) for persistence. | `O(n)` |

**How EventFlow uses it (Scenario):**
1. Suppose `EVT-101` (AI Workshop) has `max_capacity = 3`.
2. Students A, B, and C register → status becomes `Confirmed`.
3. Student D registers → event is full → `waiting_list_manager.enqueue_student("EVT-101", D)` puts D at **Position #1**.
4. Student E registers → goes to **Position #2** behind D.
5. Student B cancels → `registration_manager.cancel_registration()` automatically calls `waiting_list_manager.dequeue_next("EVT-101")`, dequeues **Student D** (first in line), and promotes D to `Confirmed`. Student E moves up to **Position #1**.

---

### B. Stack (LIFO – Last In, First Out) — `dsa/stack.py`

**Real-world purpose in EventFlow:** **Undo Last Action** history.

**Internal structure:**
- Pointer-based custom classes (no Python `list` backing):
  - `StackNode(data)`: Holds one reversible action record and a `next` pointer pointing to the node below it.
  - `Stack`: Maintains `self.top` (most recent action), `self._size`, and optional `self.max_size`.

```text
TOP → [Action 3: Most Recent]
      [Action 2]
      [Action 1: Oldest]
      ─────────────────────── (Stack Bottom)
```

**Functions & Time Complexity:**

| Function | What it does | Complexity |
| --- | --- | --- |
| `is_empty()` | Returns `True` if `self.top is None`. | `O(1)` |
| `size()` | Returns `self._size`. | `O(1)` |
| `push(item)` | Inserts a new `StackNode` at `self.top` (points `new_node.next = self.top`). Trims oldest bottom item if `max_size` is exceeded. | `O(1)` |
| `pop()` | Removes and returns `self.top.data`, shifting `top` to `top.next`. | `O(1)` |
| `peek()` | Returns `self.top.data` without removing it. | `O(1)` |
| `display()` | Traverses from `top` to bottom and returns items in LIFO order. | `O(n)` |
| `clear()` | Empties the stack. | `O(1)` |
| `to_list()` / `from_list()` | Serializes `top → bottom` to JSON; `from_list()` iterates in reverse when reloading so index `0` becomes `TOP` again. | `O(n)` |

**How Safe Undo Works (`modules/undo_manager.py`):**
When the user clicks **Undo**, `undo_last_action()` calls **`peek()` first** (not `pop()`!) and checks every system constraint before executing:

| Action Type | What Undo Does | Safety Check |
| --- | --- | --- |
| `REGISTRATION_CONFIRMED` | Deletes the confirmed registration. | Verifies record still exists and is `Confirmed`. |
| `REGISTRATION_WAITING` | Removes student from FIFO Queue & deletes waiting registration. | Verifies status is still `Waiting`. |
| `REGISTRATION_CANCELLED` | Restores registration back to `Confirmed` (or `Waiting`). | **Blocks undo** if event is full, seat was given to a promoted student, student is already registered, or event is cancelled/completed. |
| `EVENT_DELETED` | Restores deleted event node into Linked List (at its original position) along with saved registrations and waiting queue. | Blocks if Event ID already exists. |
| `EVENT_CREATED` | Deletes newly created event node from Linked List. | Blocks if active registrations exist for that event. |
| `STUDENT_DELETED` | Restores student record. | Blocks if Student ID or University Reg # collides. |
| `WAITLIST_REMOVED` | Re-enqueues removed student back into the waiting queue. | Blocks if event is gone or student is already active. |

---

### C. Singly Linked List — `dsa/linked_list.py`

**Real-world purpose in EventFlow:** Storing and managing all **university event records dynamically**.

**Internal structure:**
- `EventNode(event_data)`: Stores `event_id`, `event_name`, `event_date`, `event_category`, `max_capacity`, full `data` dict, and `self.next` reference.
- `LinkedList`: Maintains `self.head` and `self._size`.

```text
HEAD → [EVT-101 | next] → [EVT-102 | next] → [EVT-103 | next] → NULL
```

**Functions & Time Complexity:**

| Function | What it does | Complexity |
| --- | --- | --- |
| `is_empty()` / `size()` | Checks if list is empty / returns node count. | `O(1)` |
| `insert_at_beginning(event_data)` | Inserts a new node as `HEAD`. | `O(1)` |
| `insert_at_end(event_data)` | Traverses to tail node and attaches new node before `NULL`. | `O(n)` |
| `insert_at_position(event_data, position)` | Inserts a node at a 0-based index (`<=0` → head, `>=size` → tail). | `O(n)` |
| `delete_by_id(event_id)` | Unlinks node matching `event_id` and returns `(deleted_data, position)`. | `O(n)` |
| `search_by_id(event_id)` | Linear traversal from `HEAD` to locate an event. | `O(n)` |
| `search_with_trace(event_id)` | Searches while recording every visited node so the DSA Visualizer can highlight traversed (`amber`) and matched (`green`) nodes. | `O(n)` |
| `update_event(event_id, updated_data)` | Finds the node and updates its fields in place. | `O(n)` |
| `display()` | Traverses `HEAD → NULL` and returns all event dicts. | `O(n)` |
| `get_nodes_summary()` | Returns node metadata plus `next_id` pointer targets for visual diagrams. | `O(n)` |

**Where you can see it live:**
- Dashboard → **Live Linked List** widget
- Manage Events → **Singly Linked List Representation**
- Create Event → Choose **Linked List Insertion Mode** (`Beginning`, `End`, or `Custom Position`)
- DSA Visualizer → Interactive **Insert / Search (Trace Steps) / Delete** sandbox

---

### D. Bubble Sort (Manual Nested Loops) — `dsa/bubble_sort.py`

**Real-world purpose in EventFlow:** Sorting **Events**, **Students**, and custom arrays without Python's built-in `sorted()` or `list.sort()`.

**Algorithm logic:**
```python
for i in range(n - 1):
    passes += 1
    pass_swaps = 0
    for j in range(n - 1 - i):
        comparisons += 1
        if should_swap(arr[j], arr[j + 1], descending):
            temp = arr[j]
            arr[j] = arr[j + 1]
            arr[j + 1] = temp
            swaps += 1
            pass_swaps += 1
    if pass_swaps == 0:   # Early-exit optimization
        break
```

**Functions:**
- `bubble_sort(items, key_func=None, descending=False, record_steps=False, label_func=None)` — Core engine returning `{ sorted_items, comparisons, swaps, passes, steps }`.
- `bubble_sort_events(events, sort_by, order, registration_counts, record_steps)` — Sorts events by `name`, `date`, `registrations`, `capacity`, or `id`.
- `bubble_sort_students(students, sort_by, order, record_steps)` — Sorts students by `name` or `id`.
- `bubble_sort_numbers(numbers, order)` — Sorts numeric lists with complete pass-by-pass visualization trace for `/dsa-lab`.

**Complexity:**
- **Best Case:** `O(n)` (already sorted, stops after 1 pass via early exit)
- **Average / Worst Case:** `O(n²)`
- **Extra Space:** `O(1)` in-place swaps on the working copy

**Where you can see it live:**
- Manage Events (`/events`) → Sort dropdown displays live **Comparisons, Swaps, Passes** banner.
- Student Management (`/students`) → Sort by Name or Student ID with live metrics.
- Reports (`/reports`) → Ranks Event Popularity and Student Participation using Bubble Sort.
- DSA Visualizer (`/dsa-lab`) → Shows every single pass, comparison, swap, and final sorted array.

---

## 4. Backend Manager Modules (`modules/`)

1. **`EventManager` (`modules/event_manager.py`)**
   - Loads `data/events.json` into `self.linked_list`.
   - Auto-generates Event IDs (`EVT-101`, `EVT-102`, ...).
   - Validates required fields, positive capacity, status, and `deadline <= event_date`.
   - Prevents reducing capacity below current confirmed count.
   - Delegates sorting to `bubble_sort_events()`.

2. **`StudentManager` (`modules/student_manager.py`)**
   - Stores students in `data/students.json`.
   - Prevents duplicate `student_id` AND duplicate `reg_number` (case-insensitive).
   - Supports search, department filter, and manual Bubble Sort.

3. **`WaitingListManager` (`modules/waiting_list_manager.py`)**
   - Stores a dictionary mapping `event_id → Queue()`.
   - Serializes active queues in `front → rear` order into `data/waiting_lists.json`.
   - Provides dynamic 1-based FIFO positions and queue statistics.

4. **`RegistrationManager` (`modules/registration_manager.py`)**
   - Enforces all 7 rules before creating a registration:
     1. Student exists
     2. Event exists
     3. Event is not `Cancelled` or `Completed`
     4. Current date ≤ `registration_deadline` (when enabled in Settings)
     5. No duplicate active (`Confirmed` or `Waiting`) registration
     6. Confirms seat if `confirmed_count < max_capacity`
     7. Otherwise enqueues into the event's FIFO `Queue`
   - On cancellation of a confirmed seat, automatically promotes the first eligible student from the Queue.
   - When an event's capacity is increased during Edit, automatically promotes waiting students to fill the newly opened seats.

5. **`UndoManager` (`modules/undo_manager.py`)**
   - Maintains `self.stack = Stack(max_size=25)` synced with `data/action_history.json`.
   - Executes safe `peek() → validate → mutate → pop()` rollbacks.

6. **`ReportManager` (`modules/report_manager.py`)**
   - Dynamically computes all 6 dashboard KPIs, topbar live alerts, event popularity bars, Event Participation Report, and Student Participation Report. Zero hardcoded values.

---

## 5. JSON Storage Utility (`utils/storage.py`)

- **`load_json(key, default)`**: Safely loads a JSON file; returns `default` if missing, empty, or corrupted — preventing server crashes.
- **`save_json(key, data)`**: Writes to a temporary file first and atomically replaces the target file via `os.replace()` so data files are never corrupted mid-write.
- **`seed_sample_data()`**: Writes realistic sample data (8 events, 15 students, 17 registrations, 2 waiting queues, undo history, settings, and DSA lab sandbox state).
- **`ensure_storage_ready()`**: Initializes `data/` automatically on first launch only (never overwrites user changes on restart).

---

## 6. Key Flask Routes (`app.py`)

| Route | Method | Description |
| --- | --- | --- |
| `/` | GET | Admin Dashboard (KPIs, recent/upcoming events, popularity, Undo Stack, Linked List chain) |
| `/events` | GET | Manage Events (search, category/status/date filter, Bubble Sort + metrics, Linked List diagram) |
| `/events/create` | GET/POST | Create event with Linked List insertion mode |
| `/events/<event_id>` | GET | Event details, participants, waiting queue, quick register |
| `/events/<event_id>/edit` | GET/POST | Edit event (auto-promotes waiting students if capacity rises) |
| `/events/<event_id>/delete` | POST | Delete event node from Linked List + push undo snapshot |
| `/students` | GET | Student list, add form, search, department filter, Bubble Sort |
| `/students/add` | POST | Add new student (blocks duplicate ID & reg #) |
| `/students/<student_id>` | GET | Student details & event history |
| `/students/<student_id>/edit` | GET/POST | Update student details |
| `/students/<student_id>/delete` | POST | Delete student (blocked if active registrations exist) |
| `/registrations` | GET | Registrations list, filter, and registration form |
| `/register` | POST | Register student (confirm or enqueue into waiting Queue) |
| `/cancel-registration/<reg_id>` | POST | Cancel registration + FIFO auto-promote |
| `/waiting-list` | GET | FIFO waiting queues view, filter by event, stats |
| `/waiting-list/promote/<event_id>` | POST | Manually dequeue & promote next eligible waiting student |
| `/waiting-list/remove` | POST | Remove a student from waiting queue |
| `/undo` | POST | Safely undo top action from LIFO Stack |
| `/undo/discard` | POST | Discard blocked top action from Stack |
| `/undo/clear` | POST | Clear Undo Stack history |
| `/dsa-lab` | GET | DSA Laboratory interactive visualizer |
| `/dsa-lab/queue` | POST | Queue Lab (`enqueue`, `dequeue`, `peek`, `reset`) |
| `/dsa-lab/stack` | POST | Stack Lab (`push`, `pop`, `peek`, `reset`) |
| `/dsa-lab/linked-list` | POST | Linked List Lab (`insert_beginning`, `insert_end`, `insert_position`, `search`, `delete`, `reset`) |
| `/dsa-lab/bubble-sort` | POST | Bubble Sort Lab (custom numbers or live events/students) |
| `/reports` | GET | Event & Student Participation Reports and analytics |
| `/settings` | GET/POST | System profile, rules, Undo clear, sample data reset |
| `/search` | GET | Global search across Events and Students |

---

## 7. Quick Viva Questions & Answers

**Q1: Why didn't you use Python's `list` for Queue, Stack, and Linked List?**
> Because the objective is to demonstrate actual pointer-based Data Structures. In `dsa/queue.py`, `dsa/stack.py`, and `dsa/linked_list.py`, every element is stored in a custom node object linked via `.next` references.

**Q2: What happens if a confirmed student cancels when the waiting list has 2 students?**
> The `RegistrationManager` calls `dequeue_next()` on that event's FIFO `Queue`. The student at `FRONT` (Position #1) is removed in `O(1)` time and automatically promoted to `Confirmed`. The second student automatically shifts to Position #1.

**Q3: Why do you call `peek()` before `pop()` inside `UndoManager`?**
> To make Undo **safe**. If reversing a cancellation would exceed event capacity (for instance, the freed seat was already assigned to a promoted student), EventFlow refuses the undo cleanly and preserves data integrity without losing the history entry.

**Q4: How do you prove Bubble Sort is implemented manually?**
> `dsa/bubble_sort.py` uses two nested `for` loops with manual adjacent swapping (`temp = arr[j]; arr[j] = arr[j+1]; arr[j+1] = temp`) and zero calls to `sorted()` or `list.sort()`. It also records exact `comparisons`, `swaps`, `passes`, and per-pass snapshots.

**Q5: How does data survive when Flask restarts?**
> After every operation, the active manager serializes its structure (`linked_list.to_list()`, `queue.to_list()`, `stack.to_list()`) atomically into `data/*.json`. When Flask starts, each manager reloads its JSON file back into the custom Python DSA classes.

**Q6: What is the difference between `Queue` and `Stack` in one sentence?**
> A **Queue** follows **FIFO** (First In, First Out) — used for fair waiting lists — while a **Stack** follows **LIFO** (Last In, First Out) — used to undo the most recent action first.
