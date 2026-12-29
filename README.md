# EventFlow – Smart Event Management System

**Author:** Yumna Asad

**EventFlow** is a modern, web-based university event management platform built with **Python 3, Flask, HTML5, CSS3, and Jinja2** to practically demonstrate four fundamental **Data Structures and Algorithms (DSA)** implemented from scratch using custom Python classes.

---

## 1. Project Introduction

Universities regularly run workshops, seminars, sports galas, competitions, and cultural events with limited seating. Managing registrations, preventing overbooking, fairly promoting waiting students, undoing accidental admin actions, and sorting large event lists manually are error-prone tasks.

**EventFlow** solves these challenges in a clean, commercial-style SaaS dashboard where every core workflow is powered directly by custom Python DSA implementations and persisted atomically to JSON files.

---

## 2. Project Objectives

- Build a **fully functional** university event and student management web app (not a static mockup).
- Demonstrate **real backend implementations** of:
  1. **Queue (FIFO)** for event waiting lists and fair promotion.
  2. **Stack (LIFO)** for safe undo of reversible admin actions.
  3. **Singly Linked List** for dynamic event record storage and traversal.
  4. **Bubble Sort** for manual sorting with comparisons, swaps, passes, and visual trace.
- Persist all data cleanly in JSON files without requiring an external database.
- Provide an interactive **DSA Laboratory** page tailored for university presentations and viva preparation.

---

## 3. Technologies Used

| Layer | Technology |
| --- | --- |
| Backend | Python 3, Flask, custom Python DSA classes |
| Frontend | HTML5, CSS3, Jinja2 Templates |
| Storage | Atomic JSON file persistence (`data/*.json`) |
| UI Enhancement | Minimal optional vanilla JS (`static/js/ui.js`) for sidebar drawer, dismissible alerts, confirm prompts, and dropdown preview only — **zero DSA or backend logic in JS** |

**Strict Restrictions Observed:**
- No React, Vue, Angular, or frontend frameworks.
- No MySQL, SQLite, or MongoDB.
- No Python built-in sorting functions (`sorted()`, `list.sort()`) for Bubble Sort.
- Queue, Stack, and Linked List are **node/pointer-based** custom Python classes — not disguised Python lists.

---

## 4. DSA Concepts Explained (Viva Quick Guide)

### A. Queue — First In, First Out (FIFO)
- **File:** `dsa/queue.py`
- **How it works:** Linked `QueueNode` objects with `front` and `rear` pointers. New items join at `rear` (`enqueue()`); removals happen from `front` (`dequeue()`).
- **Time Complexity:** `enqueue()` O(1), `dequeue()` O(1), `peek()` O(1), `display()` O(n).
- **Where used in EventFlow:** Event waiting lists. When an event reaches `max_capacity`, new students enter its Queue. If a confirmed student cancels, the **first eligible student** in the Queue is automatically dequeued and promoted to `Confirmed`.
- **Viva One-Liner:** *"Just like a real ticket line — the first student who waited gets the first seat that opens."*

### B. Stack — Last In, First Out (LIFO)
- **File:** `dsa/stack.py`
- **How it works:** Linked `StackNode` objects with a single `top` pointer. Actions are pushed onto and popped from `top`.
- **Time Complexity:** `push()` O(1), `pop()` O(1), `peek()` O(1), `display()` O(n).
- **Where used in EventFlow:** **Undo Last Action** history (`modules/undo_manager.py`). Supports safely reversing registrations, cancellations, event deletions, event creations, student deletions, and waiting-list removals.
- **Safety Guarantee:** Before popping, EventFlow inspects with `peek()` and blocks any reversal that would overbook an event, duplicate a registration, or restore a missing dependency.
- **Viva One-Liner:** *"Like a stack of plates — the most recent action performed is always the first one undone."*

### C. Singly Linked List — Dynamic Node Chain
- **File:** `dsa/linked_list.py`
- **How it works:** `EventNode` objects storing `event_id`, `event_name`, `event_date`, `event_category`, `max_capacity`, full event metadata, and a `next` reference pointing to the next node (`NULL` at tail).
- **Implemented Methods:** `insert_at_beginning()`, `insert_at_end()`, `insert_at_position()`, `delete_by_id()`, `search_by_id()`, `search_with_trace()`, `update_event()`, `display()`.
- **Where used in EventFlow:** Actual in-memory store for all event records (`modules/event_manager.py`), visualized live as `HEAD → EVT-101 → EVT-102 → ... → NULL`.
- **Viva One-Liner:** *"Each event node points to the next, letting us insert at HEAD, tail, or any position dynamically without shifting contiguous memory."*

### D. Bubble Sort — Manual Nested Loops
- **File:** `dsa/bubble_sort.py`
- **How it works:** Two nested loops compare adjacent elements (`arr[j]` and `arr[j + 1]`) and swap them if out of order. Includes an early-exit optimization if a pass makes zero swaps.
- **Time Complexity:** Best O(n) (already sorted with early exit), Average/Worst O(n²), Space O(1) extra swaps.
- **Where used in EventFlow:** Sorting Events (by Name, Date, Registrations, Capacity) and Students (by Name, Student ID) in ascending or descending order, reporting exact **Comparisons**, **Swaps**, and **Passes**.
- **Viva One-Liner:** *"On each pass, the largest (or smallest) element bubbles up to its final sorted position through adjacent swaps."*

---

## 5. Key Features

- **Dynamic Admin Dashboard:** 6 live KPI cards, recent events, upcoming events (Bubble Sorted), recent registrations, event popularity bars, Undo History panel, and live Linked List chain.
- **Event Management (Linked List):** Auto-generated IDs, create/edit/delete/view/search/filter, Linked List insertion modes (beginning, end, custom position), deadline and status validation.
- **Student Management:** Full CRUD, duplicate prevention for both Student ID and University Registration Number, search, department filter, Bubble Sort sorting.
- **Event Registrations:** Existence checks, duplicate blocking, deadline enforcement, capacity checking, unique Registration IDs, and automatic FIFO waiting-queue promotion on cancellation or capacity increase.
- **Waiting List Management:** Per-event FIFO visual queues, dynamic queue positions, filter by event, manual Promote Next (Dequeue), and Remove from Queue.
- **DSA Laboratory (`/dsa-lab`):** Interactive backend-powered visualizers for Queue, Stack, Linked List (with search traversal highlight), and step-by-step Bubble Sort passes.
- **Reports & Analytics:** Event Participation Report, Student Participation Report, Popularity Bars, Most Popular Event, Fully Booked Events, and Waiting List Statistics.
- **Settings:** Editable university/admin profile, capacity & undo stack limits, toggles for auto-promotion and deadline enforcement, Undo Stack reset, and one-click sample data restore.

---

## 6. Project Folder Structure

```text
EventFlow/
├── app.py
├── requirements.txt
├── README.md
├── dsa/
│   ├── __init__.py
│   ├── queue.py
│   ├── stack.py
│   ├── linked_list.py
│   └── bubble_sort.py
├── modules/
│   ├── __init__.py
│   ├── event_manager.py
│   ├── student_manager.py
│   ├── registration_manager.py
│   ├── waiting_list_manager.py
│   ├── undo_manager.py
│   └── report_manager.py
├── utils/
│   ├── __init__.py
│   └── storage.py
├── data/
│   ├── events.json
│   ├── students.json
│   ├── registrations.json
│   ├── waiting_lists.json
│   ├── action_history.json
│   ├── settings.json
│   └── dsa_lab_state.json
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── events.html
│   ├── create_event.html
│   ├── event_details.html
│   ├── students.html
│   ├── student_details.html
│   ├── registrations.html
│   ├── waiting_list.html
│   ├── dsa_visualizer.html
│   ├── reports.html
│   ├── settings.html
│   └── search_results.html
└── static/
    ├── css/
    │   └── style.css
    ├── images/
    │   └── logo.svg
    └── js/
        └── ui.js
```

---

## 7. Installation and Setup

### Windows

1. Install **Python 3.10 or newer** from python.org and tick **Add Python to PATH** during installation.
2. Extract the project, then open Command Prompt or PowerShell inside the project folder.
3. Install the dependency:

   ```bat
   py -m pip install -r requirements.txt
   ```

4. Start EventFlow:

   ```bat
   py app.py
   ```

   Or double-click `RUN.bat`.

### macOS

1. Install **Python 3.10 or newer**.
2. Open Terminal inside the project folder.
3. Install the dependency and start the app:

   ```bash
   python3 -m pip install -r requirements.txt
   python3 app.py
   ```

### Linux

1. Install **Python 3.10 or newer** and pip using your distribution package manager.
2. Open a terminal inside the project folder.
3. Install the dependency and start the app:

   ```bash
   python3 -m pip install -r requirements.txt
   python3 app.py
   ```

   Or run `./run.sh`.

---

## 8. How to Run the Project

After starting the app on any platform, open your browser and go to:

```text
http://127.0.0.1:5000
```

Sample data initializes automatically on first launch:
- **8 University Events** (including Upcoming, Ongoing, and Completed events)
- **15 Registered Students**
- **17 Registrations** (Confirmed, Waiting, and Cancelled)
- **2 Events with Active FIFO Waiting Queues** (`EVT-101` and `EVT-103`)

> The included students, email addresses, and phone numbers are fictional demo data created only for presentation and testing.

---

## 9. Authentication

EventFlow opens directly into the Admin Dashboard for effortless university demo and viva evaluation (no login barrier required). Admin profile metadata can be customized under **Settings**.

---

## 10. Screenshots

### Dashboard
![Dashboard](screenshots/dashboard.png)

### Manage Events
![Manage Events](screenshots/events.png)

### DSA Laboratory & Interactive Visualizer
![DSA Laboratory](screenshots/dsa-lab.png)

### Reports & Analytics
![Reports & Analytics](screenshots/reports.png)

---

## 11. Future Improvements

- Role-based authentication (Admin vs. Student self-service portal)
- Automated email notifications on waiting-list promotion
- CSV / PDF export for Event & Student Participation Reports
- QR-code check-in pass generation for confirmed participants
- Additional DSA comparisons (e.g., Merge Sort / Quick Sort vs. Bubble Sort runtime chart)

---

## 12. Author

**Yumna Asad**
