"""
EventFlow – Smart Event Management System
University-level Data Structures & Algorithms (DSA) Project in Python/Flask.

Demonstrates real backend implementations of:
  1. Queue (FIFO)        -> Event waiting lists
  2. Stack (LIFO)        -> Safe Undo Last Action history
  3. Singly Linked List  -> Dynamic event record management
  4. Bubble Sort         -> Manual nested-loop sorting with step/pass metrics
"""

import os
from datetime import datetime
from flask import Flask, flash, redirect, render_template, request, url_for

from dsa import (
    Queue,
    Stack,
    LinkedList,
    bubble_sort_numbers,
    bubble_sort_events,
    bubble_sort_students,
)
from modules import (
    EVENT_CATEGORIES,
    EVENT_STATUSES,
    EventManager,
    StudentManager,
    WaitingListManager,
    RegistrationManager,
    UndoManager,
    ReportManager,
)
from utils import (
    ensure_storage_ready,
    get_default_dsa_lab_state,
    get_default_settings,
    load_json,
    save_json,
    seed_sample_data,
)

app = Flask(__name__)
app.secret_key = os.environ.get("EVENTFLOW_SECRET_KEY", "eventflow-dsa-secret-key-2027")

# Ensure data/ directory and sample dataset exist on first launch
ensure_storage_ready()


def get_settings():
    """Load current system settings safely."""
    defaults = get_default_settings()
    stored = load_json("settings", default=defaults)
    merged = dict(defaults)
    if isinstance(stored, dict):
        merged.update(stored)
    return merged


# Instantiate modular backend managers backed by custom DSA classes
event_manager = EventManager()
student_manager = StudentManager()
waiting_list_manager = WaitingListManager()
registration_manager = RegistrationManager(
    event_manager,
    student_manager,
    waiting_list_manager,
    settings_provider=get_settings,
)
undo_manager = UndoManager(
    event_manager,
    student_manager,
    registration_manager,
    waiting_list_manager,
    settings_provider=get_settings,
)
report_manager = ReportManager(
    event_manager,
    student_manager,
    registration_manager,
    waiting_list_manager,
)


def reload_all_managers():
    """Reload every manager from JSON files (used after sample data reset)."""
    event_manager.reload()
    student_manager.reload()
    waiting_list_manager.reload()
    registration_manager.reload()
    undo_manager.reload()


def _safe_redirect_back(default_endpoint="dashboard"):
    """Redirect back to same-host referrer if available, else default endpoint."""
    ref = request.form.get("next") or request.referrer
    if ref and ref.startswith(request.host_url):
        return redirect(ref)
    if ref and ref.startswith("/"):
        return redirect(ref)
    return redirect(url_for(default_endpoint))


def _load_lab_state():
    defaults = get_default_dsa_lab_state()
    state = load_json("dsa_lab", default=defaults)
    if not isinstance(state, dict):
        state = dict(defaults)
    for key, val in defaults.items():
        if key not in state:
            state[key] = val
    return state


def _save_lab_state(state):
    save_json("dsa_lab", state)


def _parse_number_sequence(raw_text):
    """Parse comma/space separated numbers cleanly for Bubble Sort Lab."""
    cleaned = str(raw_text or "").replace(",", " ").split()
    if not cleaned:
        return None, "Please enter at least one number (e.g., 40, 10, 30, 20)."
    if len(cleaned) > 16:
        return None, "Please enter 16 or fewer numbers so every pass renders clearly."
    numbers = []
    for token in cleaned:
        try:
            if "." in token:
                numbers.append(float(token))
            else:
                numbers.append(int(token))
        except ValueError:
            return None, f"Invalid number '{token}'. Enter integers or decimals separated by commas."
    return numbers, None


@app.context_processor
def inject_global_template_vars():
    """Provide settings, alerts, waiting badge, and undo info to every page."""
    settings = get_settings()
    notifications = report_manager.get_notifications()
    return {
        "app_settings": settings,
        "nav_notifications": notifications,
        "nav_notification_count": len(notifications),
        "nav_waiting_count": waiting_list_manager.get_total_waiting_count(),
        "nav_undo_count": undo_manager.size(),
        "event_categories": EVENT_CATEGORIES,
        "event_statuses": EVENT_STATUSES,
        "current_year": datetime.now().year,
    }


# ---------------------------------------------------------------------------
# 1. DASHBOARD
# ---------------------------------------------------------------------------

@app.route("/")
def dashboard():
    stats = report_manager.get_dashboard_stats()
    all_events = event_manager.get_all_events()

    # Recent events (latest 5 from Linked List reversed without mutating)
    recent_events = []
    for ev in reversed(all_events[-5:]):
        row = dict(ev)
        row["seat"] = registration_manager.get_event_seat_info(ev)
        recent_events.append(row)

    # Upcoming events sorted by date via custom Bubble Sort
    upcoming_raw = [ev for ev in all_events if ev.get("status") == "Upcoming"]
    upcoming_sorted = event_manager.sort_events(upcoming_raw, sort_by="date", order="asc")["sorted_items"]
    upcoming_events = []
    for ev in upcoming_sorted[:4]:
        row = dict(ev)
        row["seat"] = registration_manager.get_event_seat_info(ev)
        upcoming_events.append(row)

    recent_registrations = registration_manager.get_all_registrations()[:6]
    popularity = report_manager.get_event_popularity_list()[:5]
    undo_history = undo_manager.get_history()[:6]

    return render_template(
        "dashboard.html",
        page_title="Dashboard",
        active_page="dashboard",
        stats=stats,
        recent_events=recent_events,
        upcoming_events=upcoming_events,
        recent_registrations=recent_registrations,
        popularity=popularity,
        undo_history=undo_history,
        linked_list_nodes=event_manager.get_linked_list_nodes(),
    )


# ---------------------------------------------------------------------------
# 2. GLOBAL SEARCH
# ---------------------------------------------------------------------------

@app.route("/search")
def global_search():
    query = request.args.get("q", "").strip()
    matched_events = event_manager.search_and_filter(query=query)
    matched_students = student_manager.search_students(query=query)
    for ev in matched_events:
        ev["seat"] = registration_manager.get_event_seat_info(ev)

    return render_template(
        "search_results.html",
        page_title="Search Results",
        active_page="",
        query=query,
        matched_events=matched_events,
        matched_students=matched_students,
    )


# ---------------------------------------------------------------------------
# 3. EVENT MANAGEMENT (Linked List + Bubble Sort)
# ---------------------------------------------------------------------------

@app.route("/events")
def events_list():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()
    event_date = request.args.get("date", "").strip()
    sort_by = request.args.get("sort_by", "").strip()
    order = request.args.get("order", "asc").strip().lower()
    if order not in ("asc", "desc"):
        order = "asc"

    filtered = event_manager.search_and_filter(
        query=query,
        category=category,
        status=status,
        event_date=event_date,
    )
    reg_counts = registration_manager.get_confirmed_counts_map()

    sort_metrics = None
    if sort_by in ("name", "date", "registrations", "id", "capacity"):
        sort_result = event_manager.sort_events(
            filtered,
            sort_by=sort_by,
            order=order,
            registration_counts=reg_counts,
        )
        display_events = sort_result["sorted_items"]
        sort_metrics = {
            "sort_by": sort_by,
            "order": order,
            "comparisons": sort_result["comparisons"],
            "swaps": sort_result["swaps"],
            "passes": sort_result["passes"],
        }
    else:
        display_events = filtered

    for ev in display_events:
        ev["seat"] = registration_manager.get_event_seat_info(ev)

    return render_template(
        "events.html",
        page_title="Manage Events",
        active_page="events",
        events=display_events,
        query=query,
        selected_category=category,
        selected_status=status,
        selected_date=event_date,
        sort_by=sort_by,
        order=order,
        sort_metrics=sort_metrics,
        linked_list_nodes=event_manager.get_linked_list_nodes(),
        linked_list_size=event_manager.get_linked_list_size(),
    )


@app.route("/events/create", methods=["GET", "POST"])
def create_event():
    suggested_id = event_manager.generate_event_id()
    form_data = {
        "event_id": suggested_id,
        "max_capacity": get_settings().get("default_max_capacity", 50),
        "status": "Upcoming",
        "insert_mode": "end",
        "position": event_manager.get_linked_list_size(),
    }

    if request.method == "POST":
        form_data = {
            "event_id": request.form.get("event_id", "").strip() or suggested_id,
            "event_name": request.form.get("event_name", "").strip(),
            "event_category": request.form.get("event_category", "").strip(),
            "description": request.form.get("description", "").strip(),
            "event_date": request.form.get("event_date", "").strip(),
            "event_time": request.form.get("event_time", "").strip(),
            "location": request.form.get("location", "").strip(),
            "max_capacity": request.form.get("max_capacity", "").strip(),
            "registration_deadline": request.form.get("registration_deadline", "").strip(),
            "status": request.form.get("status", "Upcoming").strip(),
            "insert_mode": request.form.get("insert_mode", "end").strip(),
            "position": request.form.get("position", "").strip(),
        }
        created, error = event_manager.create_event(
            form_data,
            insert_mode=form_data["insert_mode"],
            position=form_data["position"] if form_data["position"] != "" else None,
        )
        if error:
            flash(error, "danger")
        else:
            undo_manager.record_action(
                "EVENT_CREATED",
                f"Created event '{created['event_name']}' ({created['event_id']})",
                {"event_id": created["event_id"]},
            )
            flash(
                f"Event '{created['event_name']}' ({created['event_id']}) added to Linked List successfully.",
                "success",
            )
            return redirect(url_for("event_details", event_id=created["event_id"]))

    return render_template(
        "create_event.html",
        page_title="Create Event",
        active_page="create_event",
        is_edit=False,
        form_data=form_data,
        linked_list_size=event_manager.get_linked_list_size(),
    )


@app.route("/events/<event_id>")
def event_details(event_id):
    event = event_manager.get_event_by_id(event_id)
    if event is None:
        flash(f"Event '{event_id}' was not found.", "danger")
        return redirect(url_for("events_list"))

    seat = registration_manager.get_event_seat_info(event)
    regs = registration_manager.get_event_registrations(event_id)
    confirmed_regs = [r for r in regs if r.get("status") == "Confirmed"]
    cancelled_regs = [r for r in regs if r.get("status") == "Cancelled"]
    waiting_entries = waiting_list_manager.get_event_waiting_list(event_id)

    # Locate node position and next pointer inside Linked List
    nodes = event_manager.get_linked_list_nodes()
    node_info = None
    for n in nodes:
        if n["event_id"] == event_id:
            node_info = n
            break

    return render_template(
        "event_details.html",
        page_title=event["event_name"],
        active_page="events",
        event=event,
        seat=seat,
        confirmed_regs=confirmed_regs,
        cancelled_regs=cancelled_regs,
        waiting_entries=waiting_entries,
        node_info=node_info,
        all_students=student_manager.get_all_students(),
    )


@app.route("/events/<event_id>/edit", methods=["GET", "POST"])
def edit_event(event_id):
    event = event_manager.get_event_by_id(event_id)
    if event is None:
        flash(f"Event '{event_id}' was not found.", "danger")
        return redirect(url_for("events_list"))

    form_data = dict(event)
    confirmed_count = registration_manager.get_confirmed_count(event_id)

    if request.method == "POST":
        form_data = {
            "event_id": event_id,
            "event_name": request.form.get("event_name", "").strip(),
            "event_category": request.form.get("event_category", "").strip(),
            "description": request.form.get("description", "").strip(),
            "event_date": request.form.get("event_date", "").strip(),
            "event_time": request.form.get("event_time", "").strip(),
            "location": request.form.get("location", "").strip(),
            "max_capacity": request.form.get("max_capacity", "").strip(),
            "registration_deadline": request.form.get("registration_deadline", "").strip(),
            "status": request.form.get("status", "Upcoming").strip(),
        }
        updated, error = event_manager.update_event(
            event_id,
            form_data,
            confirmed_count=confirmed_count,
        )
        if error:
            flash(error, "danger")
        else:
            promoted = []
            if get_settings().get("auto_promote_waiting_list", True):
                promoted = registration_manager.auto_promote_for_available_seats(event_id)
            msg = f"Event '{updated['event_name']}' updated successfully."
            if promoted:
                names = ", ".join(p["student_name"] for p in promoted)
                msg += f" Promoted {len(promoted)} waiting student(s): {names}."
            flash(msg, "success")
            return redirect(url_for("event_details", event_id=event_id))

    return render_template(
        "create_event.html",
        page_title=f"Edit {event['event_name']}",
        active_page="events",
        is_edit=True,
        form_data=form_data,
        confirmed_count=confirmed_count,
        linked_list_size=event_manager.get_linked_list_size(),
    )


@app.route("/events/<event_id>/delete", methods=["POST"])
def delete_event(event_id):
    deleted, position = event_manager.delete_event(event_id)
    if deleted is None:
        flash(f"Event '{event_id}' not found.", "danger")
        return redirect(url_for("events_list"))

    removed_regs = registration_manager.remove_records_for_event(event_id)
    removed_queue = waiting_list_manager.remove_event_queue(event_id)

    undo_manager.record_action(
        "EVENT_DELETED",
        f"Deleted event '{deleted['event_name']}' ({event_id}) from Linked List",
        {
            "event_data": deleted,
            "position": position,
            "registrations": removed_regs,
            "waiting_queue": removed_queue,
        },
    )
    flash(
        f"Event '{deleted['event_name']}' ({event_id}) deleted from Linked List. "
        f"You can restore it using Undo.",
        "warning",
    )
    return redirect(url_for("events_list"))


# ---------------------------------------------------------------------------
# 4. STUDENT MANAGEMENT (Bubble Sort)
# ---------------------------------------------------------------------------

@app.route("/students")
def students_list():
    query = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    sort_by = request.args.get("sort_by", "").strip()
    order = request.args.get("order", "asc").strip().lower()
    if order not in ("asc", "desc"):
        order = "asc"

    filtered = student_manager.search_students(query=query, department=department)
    sort_metrics = None
    if sort_by in ("name", "id"):
        sort_result = student_manager.sort_students(filtered, sort_by=sort_by, order=order)
        display_students = sort_result["sorted_items"]
        sort_metrics = {
            "sort_by": sort_by,
            "order": order,
            "comparisons": sort_result["comparisons"],
            "swaps": sort_result["swaps"],
            "passes": sort_result["passes"],
        }
    else:
        display_students = filtered

    for stu in display_students:
        stu_regs = registration_manager.get_student_registrations(stu["student_id"])
        stu["confirmed_count"] = sum(1 for r in stu_regs if r.get("status") == "Confirmed")
        stu["waiting_count"] = sum(1 for r in stu_regs if r.get("status") == "Waiting")

    return render_template(
        "students.html",
        page_title="Student Management",
        active_page="students",
        students=display_students,
        suggested_id=student_manager.generate_student_id(),
        departments=student_manager.get_departments(),
        query=query,
        selected_department=department,
        sort_by=sort_by,
        order=order,
        sort_metrics=sort_metrics,
        editing_student=None,
    )


@app.route("/students/add", methods=["POST"])
def add_student():
    data = {
        "student_id": request.form.get("student_id", "").strip(),
        "full_name": request.form.get("full_name", "").strip(),
        "email": request.form.get("email", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "department": request.form.get("department", "").strip(),
        "semester": request.form.get("semester", "").strip(),
        "reg_number": request.form.get("reg_number", "").strip(),
    }
    student, error = student_manager.add_student(data)
    if error:
        flash(error, "danger")
    else:
        flash(f"Student '{student['full_name']}' ({student['student_id']}) added successfully.", "success")
    return redirect(url_for("students_list"))


@app.route("/students/<student_id>")
def student_details(student_id):
    student = student_manager.get_student_by_id(student_id)
    if student is None:
        flash(f"Student '{student_id}' not found.", "danger")
        return redirect(url_for("students_list"))

    registrations = registration_manager.get_student_registrations(student_id)
    for reg in registrations:
        if reg.get("status") == "Waiting":
            reg["queue_position"] = waiting_list_manager.get_position(reg["event_id"], student_id)
        else:
            reg["queue_position"] = None

    return render_template(
        "student_details.html",
        page_title=student["full_name"],
        active_page="students",
        student=student,
        registrations=registrations,
        events=event_manager.get_all_events(),
    )


@app.route("/students/<student_id>/edit", methods=["GET", "POST"])
def edit_student(student_id):
    student = student_manager.get_student_by_id(student_id)
    if student is None:
        flash(f"Student '{student_id}' not found.", "danger")
        return redirect(url_for("students_list"))

    if request.method == "POST":
        data = {
            "full_name": request.form.get("full_name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "phone": request.form.get("phone", "").strip(),
            "department": request.form.get("department", "").strip(),
            "semester": request.form.get("semester", "").strip(),
            "reg_number": request.form.get("reg_number", "").strip(),
        }
        updated, error = student_manager.update_student(student_id, data)
        if error:
            flash(error, "danger")
        else:
            # Keep display names synced inside existing registrations/queues
            for reg in registration_manager.registrations:
                if reg.get("student_id") == updated["student_id"]:
                    reg["student_name"] = updated["full_name"]
                    reg["email"] = updated["email"]
            registration_manager.save()
            flash(f"Student '{updated['full_name']}' updated successfully.", "success")
            return redirect(url_for("students_list"))

    all_students = student_manager.get_all_students()
    for stu in all_students:
        stu_regs = registration_manager.get_student_registrations(stu["student_id"])
        stu["confirmed_count"] = sum(1 for r in stu_regs if r.get("status") == "Confirmed")
        stu["waiting_count"] = sum(1 for r in stu_regs if r.get("status") == "Waiting")

    return render_template(
        "students.html",
        page_title="Edit Student",
        active_page="students",
        students=all_students,
        suggested_id=student_manager.generate_student_id(),
        departments=student_manager.get_departments(),
        query="",
        selected_department="",
        sort_by="",
        order="asc",
        sort_metrics=None,
        editing_student=student,
    )


@app.route("/students/<student_id>/delete", methods=["POST"])
def delete_student(student_id):
    active_regs = [
        r for r in registration_manager.get_student_registrations(student_id)
        if r.get("status") in ("Confirmed", "Waiting")
    ]
    if active_regs:
        flash(
            f"Cannot delete student {student_id}: they have {len(active_regs)} active "
            f"event registration(s). Cancel those registrations first.",
            "danger",
        )
        return redirect(url_for("students_list"))

    deleted = student_manager.delete_student(student_id)
    if deleted is None:
        flash(f"Student '{student_id}' not found.", "danger")
    else:
        undo_manager.record_action(
            "STUDENT_DELETED",
            f"Deleted student '{deleted['full_name']}' ({deleted['student_id']})",
            {"student_data": deleted},
        )
        flash(
            f"Student '{deleted['full_name']}' ({deleted['student_id']}) deleted. "
            f"You can restore them using Undo.",
            "warning",
        )
    return redirect(url_for("students_list"))


# ---------------------------------------------------------------------------
# 5. EVENT REGISTRATIONS
# ---------------------------------------------------------------------------

@app.route("/registrations")
def registrations_list():
    query = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    event_id = request.args.get("event_id", "").strip()

    records = registration_manager.search_and_filter(
        query=query,
        status=status,
        event_id=event_id,
    )
    events = event_manager.get_all_events()
    for ev in events:
        ev["seat"] = registration_manager.get_event_seat_info(ev)

    return render_template(
        "registrations.html",
        page_title="Event Registrations",
        active_page="registrations",
        registrations=records,
        events=events,
        students=student_manager.get_all_students(),
        query=query,
        selected_status=status,
        selected_event_id=event_id,
        prefill_event_id=request.args.get("prefill_event", ""),
        prefill_student_id=request.args.get("prefill_student", ""),
    )


@app.route("/register", methods=["POST"])
def register_student():
    student_id = request.form.get("student_id", "").strip()
    event_id = request.form.get("event_id", "").strip()
    email = request.form.get("email", "").strip()

    if not student_id or not event_id:
        flash("Please provide both a Student ID and an Event.", "danger")
        return _safe_redirect_back("registrations_list")

    result, error = registration_manager.register_student(
        student_id=student_id,
        event_id=event_id,
        email_override=email,
    )
    if error:
        flash(error, "danger")
        return _safe_redirect_back("registrations_list")

    reg = result["registration"]
    if reg["status"] == "Confirmed":
        undo_manager.record_action(
            "REGISTRATION_CONFIRMED",
            f"Registered {reg['student_name']} ({reg['student_id']}) for {reg['event_name']}",
            {
                "registration_id": reg["registration_id"],
                "student_id": reg["student_id"],
                "event_id": reg["event_id"],
            },
        )
        flash(
            f"Registration confirmed! ID: {reg['registration_id']} — "
            f"{reg['student_name']} is enrolled in {reg['event_name']}.",
            "success",
        )
    else:
        pos = result["queue_position"]
        undo_manager.record_action(
            "REGISTRATION_WAITING",
            f"Queued {reg['student_name']} ({reg['student_id']}) for {reg['event_name']}",
            {
                "registration_id": reg["registration_id"],
                "student_id": reg["student_id"],
                "event_id": reg["event_id"],
            },
        )
        flash(
            f"Event is at full capacity! {reg['student_name']} was added to the FIFO "
            f"waiting queue for {reg['event_name']} at Position #{pos} (ID: {reg['registration_id']}).",
            "warning",
        )

    return _safe_redirect_back("registrations_list")


@app.route("/cancel-registration/<registration_id>", methods=["POST"])
def cancel_registration(registration_id):
    result, error = registration_manager.cancel_registration(registration_id)
    if error:
        flash(error, "danger")
        return _safe_redirect_back("registrations_list")

    cancelled = result["cancelled"]
    promoted = result["promoted"]

    undo_manager.record_action(
        "REGISTRATION_CANCELLED",
        f"Cancelled registration {registration_id} for {cancelled['student_name']} ({cancelled['event_name']})",
        {
            "registration_id": registration_id,
            "student_id": cancelled["student_id"],
            "event_id": cancelled["event_id"],
            "previous_status": result["previous_status"],
            "promoted_registration_id": promoted["registration_id"] if promoted else None,
            "queue_entry": result["removed_queue_entry"],
        },
    )

    msg = f"Registration {registration_id} for {cancelled['student_name']} has been cancelled."
    if promoted:
        msg += (
            f" FIFO Auto-Promote: {promoted['student_name']} ({promoted['student_id']}) "
            f"was dequeued from the waiting list and Confirmed!"
        )
    flash(msg, "info")
    return _safe_redirect_back("registrations_list")


# ---------------------------------------------------------------------------
# 6. WAITING LIST MANAGEMENT (Queue FIFO)
# ---------------------------------------------------------------------------

@app.route("/waiting-list")
def waiting_list():
    event_filter = request.args.get("event_id", "").strip()
    events = event_manager.get_all_events()
    events_map = {e["event_id"]: e for e in events}

    entries = waiting_list_manager.get_all_waiting_entries(event_filter=event_filter)
    queues_grouped = waiting_list_manager.get_queues_grouped(events_map=events_map)
    if event_filter:
        queues_grouped = [g for g in queues_grouped if g["event_id"] == event_filter]

    stats = waiting_list_manager.get_stats()

    # Attach live seat count to each grouped queue
    for group in queues_grouped:
        ev = events_map.get(group["event_id"])
        group["seat"] = registration_manager.get_event_seat_info(ev) if ev else None

    return render_template(
        "waiting_list.html",
        page_title="Waiting List (FIFO Queue)",
        active_page="waiting_list",
        entries=entries,
        queues_grouped=queues_grouped,
        stats=stats,
        events=events,
        selected_event_id=event_filter,
    )


@app.route("/waiting-list/promote/<event_id>", methods=["POST"])
def promote_waiting_student(event_id):
    promoted, error = registration_manager.promote_next_eligible(event_id)
    if error:
        flash(error, "warning")
    else:
        flash(
            f"Dequeued & promoted {promoted['student_name']} ({promoted['student_id']}) "
            f"to Confirmed for {promoted['event_name']}!",
            "success",
        )
    return _safe_redirect_back("waiting_list")


@app.route("/waiting-list/remove", methods=["POST"])
def remove_waiting_student():
    event_id = request.form.get("event_id", "").strip()
    registration_id = request.form.get("registration_id", "").strip()

    removed, error = registration_manager.remove_from_waiting_list(event_id, registration_id)
    if error:
        flash(error, "danger")
    else:
        undo_manager.record_action(
            "WAITLIST_REMOVED",
            f"Removed {removed['student_name']} from waiting queue ({event_id})",
            {
                "event_id": event_id,
                "registration_id": registration_id,
                "queue_entry": removed,
            },
        )
        flash(f"Removed {removed['student_name']} from the waiting queue.", "info")
    return _safe_redirect_back("waiting_list")


# ---------------------------------------------------------------------------
# 7. STACK UNDO ACTIONS
# ---------------------------------------------------------------------------

@app.route("/undo", methods=["POST"])
def undo_action():
    success, message = undo_manager.undo_last_action()
    flash(message, "success" if success else "warning")
    return _safe_redirect_back("dashboard")


@app.route("/undo/discard", methods=["POST"])
def discard_undo_top():
    removed = undo_manager.discard_top()
    if removed:
        flash(f"Discarded action from Undo Stack: {removed.get('description', '')}", "info")
    else:
        flash("Undo Stack is already empty.", "warning")
    return _safe_redirect_back("dashboard")


@app.route("/undo/clear", methods=["POST"])
def clear_undo_history():
    undo_manager.clear_history()
    flash("Undo Stack history cleared.", "info")
    return _safe_redirect_back("settings")


# ---------------------------------------------------------------------------
# 8. DSA LABORATORY / VISUALIZER
# ---------------------------------------------------------------------------

def _render_dsa_lab(
    state,
    queue_result=None,
    stack_result=None,
    ll_result=None,
    ll_search_trace=None,
    sort_result=None,
    sort_source="numbers",
    active_tab="all",
):
    """Render the DSA Laboratory page using real custom Python DSA classes."""
    lab_queue = Queue.from_list(state.get("queue", []))
    lab_stack = Stack.from_list(state.get("stack", []))
    lab_ll = LinkedList.from_list(state.get("linked_list", []))

    # Default Bubble Sort visualization on first GET
    if sort_result is None:
        nums, err = _parse_number_sequence(state.get("bubble_sort_input", "40, 10, 30, 20"))
        if nums:
            sort_result = bubble_sort_numbers(nums, order=state.get("bubble_sort_order", "asc"))
            sort_result["input_display"] = ", ".join(str(n) for n in nums)
            sort_result["order"] = state.get("bubble_sort_order", "asc")
            sort_result["label"] = "Custom Number Array"

    events_map = {e["event_id"]: e for e in event_manager.get_all_events()}

    return render_template(
        "dsa_visualizer.html",
        page_title="DSA Laboratory",
        active_page="dsa_lab",
        active_tab=active_tab,
        # Lab Queue
        lab_queue_items=lab_queue.display(),
        lab_queue_size=lab_queue.size(),
        lab_queue_front=lab_queue.peek(),
        queue_result=queue_result,
        # Lab Stack
        lab_stack_items=lab_stack.display(),
        lab_stack_size=lab_stack.size(),
        lab_stack_top=lab_stack.peek(),
        stack_result=stack_result,
        # Lab Linked List
        lab_ll_nodes=lab_ll.get_nodes_summary(),
        lab_ll_size=lab_ll.size(),
        ll_result=ll_result,
        ll_search_trace=ll_search_trace,
        # Bubble Sort
        bubble_sort_input=state.get("bubble_sort_input", "40, 10, 30, 20, 50, 15"),
        bubble_sort_order=state.get("bubble_sort_order", "asc"),
        sort_result=sort_result,
        sort_source=sort_source,
        # Live System Structures (real runtime data!)
        live_queues=waiting_list_manager.get_queues_grouped(events_map=events_map),
        live_stack_items=undo_manager.get_history()[:6],
        live_ll_nodes=event_manager.get_linked_list_nodes(),
    )


@app.route("/dsa-lab")
def dsa_lab():
    state = _load_lab_state()
    tab = request.args.get("tab", "all")
    return _render_dsa_lab(state, active_tab=tab)


@app.route("/dsa-lab/queue", methods=["POST"])
def dsa_lab_queue():
    state = _load_lab_state()
    q = Queue.from_list(state.get("queue", []))
    action = request.form.get("action", "")
    result = None

    if action == "enqueue":
        label = request.form.get("label", "").strip()
        if not label:
            result = {"type": "danger", "message": "Enter a student name to enqueue."}
        else:
            code = f"S-{q.size() + 1:02d}"
            q.enqueue({"id": code, "label": label})
            state["queue"] = q.to_list()
            _save_lab_state(state)
            result = {"type": "success", "message": f"enqueue('{label}') → Added at REAR (size = {q.size()})."}
    elif action == "dequeue":
        removed = q.dequeue()
        state["queue"] = q.to_list()
        _save_lab_state(state)
        if removed is None:
            result = {"type": "warning", "message": "dequeue() → Queue is empty (Underflow)."}
        else:
            result = {"type": "info", "message": f"dequeue() → Removed '{removed['label']}' from FRONT (FIFO)."}
    elif action == "peek":
        front = q.peek()
        if front is None:
            result = {"type": "warning", "message": "peek() → Queue is empty."}
        else:
            result = {"type": "info", "message": f"peek() → FRONT element is '{front['label']}'."}
    elif action == "reset":
        state["queue"] = get_default_dsa_lab_state()["queue"]
        _save_lab_state(state)
        result = {"type": "info", "message": "Queue sandbox reset to default sample nodes."}

    return _render_dsa_lab(state, queue_result=result, active_tab="queue")


@app.route("/dsa-lab/stack", methods=["POST"])
def dsa_lab_stack():
    state = _load_lab_state()
    s = Stack.from_list(state.get("stack", []))
    action = request.form.get("action", "")
    result = None

    if action == "push":
        label = request.form.get("label", "").strip()
        if not label:
            result = {"type": "danger", "message": "Enter an action label to push."}
        else:
            s.push({"label": label})
            state["stack"] = s.to_list()
            _save_lab_state(state)
            result = {"type": "success", "message": f"push('{label}') → Placed at TOP (size = {s.size()})."}
    elif action == "pop":
        removed = s.pop()
        state["stack"] = s.to_list()
        _save_lab_state(state)
        if removed is None:
            result = {"type": "warning", "message": "pop() → Stack is empty (Underflow)."}
        else:
            result = {"type": "info", "message": f"pop() → Removed '{removed['label']}' from TOP (LIFO)."}
    elif action == "peek":
        top = s.peek()
        if top is None:
            result = {"type": "warning", "message": "peek() → Stack is empty."}
        else:
            result = {"type": "info", "message": f"peek() → TOP element is '{top['label']}'."}
    elif action == "reset":
        state["stack"] = get_default_dsa_lab_state()["stack"]
        _save_lab_state(state)
        result = {"type": "info", "message": "Stack sandbox reset to default sample actions."}

    return _render_dsa_lab(state, stack_result=result, active_tab="stack")


@app.route("/dsa-lab/linked-list", methods=["POST"])
def dsa_lab_linked_list():
    state = _load_lab_state()
    ll = LinkedList.from_list(state.get("linked_list", []))
    action = request.form.get("action", "")
    result = None
    search_trace = None

    if action in ("insert_beginning", "insert_end", "insert_position"):
        eid = request.form.get("event_id", "").strip()
        ename = request.form.get("event_name", "").strip()
        if not eid or not ename:
            result = {"type": "danger", "message": "Provide both Event ID and Event Name to insert a node."}
        elif ll.search_by_id(eid) is not None:
            result = {"type": "danger", "message": f"Node with Event ID '{eid}' already exists."}
        else:
            node_data = {
                "event_id": eid,
                "event_name": ename,
                "event_date": datetime.now().strftime("%Y-%m-%d"),
                "event_category": "Workshops",
                "max_capacity": 20,
            }
            if action == "insert_beginning":
                ll.insert_at_beginning(node_data)
                result = {"type": "success", "message": f"insert_at_beginning('{eid}') → New HEAD node added."}
            elif action == "insert_end":
                ll.insert_at_end(node_data)
                result = {"type": "success", "message": f"insert_at_end('{eid}') → Appended before NULL."}
            else:
                try:
                    pos = int(request.form.get("position", 0))
                except ValueError:
                    pos = 0
                ll.insert_at_position(node_data, pos)
                result = {"type": "success", "message": f"insert_at_position('{eid}', {pos}) → Node linked."}
            state["linked_list"] = ll.to_list()
            _save_lab_state(state)

    elif action == "delete":
        eid = request.form.get("event_id", "").strip()
        deleted, pos = ll.delete_by_id(eid)
        if deleted is None:
            result = {"type": "warning", "message": f"delete_by_id('{eid}') → Node not found."}
        else:
            state["linked_list"] = ll.to_list()
            _save_lab_state(state)
            result = {"type": "info", "message": f"delete_by_id('{eid}') → Removed node at index {pos}."}

    elif action == "search":
        eid = request.form.get("event_id", "").strip()
        found, trace, pos = ll.search_with_trace(eid)
        search_trace = trace
        if found:
            result = {"type": "success", "message": f"search_by_id('{eid}') → Found '{found['event_name']}' at index {pos} ({len(trace)} step(s))."}
        else:
            result = {"type": "warning", "message": f"search_by_id('{eid}') → Reached NULL; not found ({len(trace)} step(s))."}

    elif action == "reset":
        state["linked_list"] = get_default_dsa_lab_state()["linked_list"]
        _save_lab_state(state)
        result = {"type": "info", "message": "Linked List sandbox reset to default sample nodes."}

    return _render_dsa_lab(
        state,
        ll_result=result,
        ll_search_trace=search_trace,
        active_tab="linked_list",
    )


@app.route("/dsa-lab/bubble-sort", methods=["POST"])
def dsa_lab_bubble_sort():
    state = _load_lab_state()
    source = request.form.get("source", "numbers")
    order = request.form.get("order", "asc")
    if order not in ("asc", "desc"):
        order = "asc"
    sort_result = None

    if source == "numbers":
        raw_input = request.form.get("numbers", "").strip()
        nums, error = _parse_number_sequence(raw_input)
        if error:
            flash(error, "danger")
        else:
            state["bubble_sort_input"] = raw_input
            state["bubble_sort_order"] = order
            _save_lab_state(state)
            sort_result = bubble_sort_numbers(nums, order=order)
            sort_result["input_display"] = ", ".join(str(n) for n in nums)
            sort_result["order"] = order
            sort_result["label"] = "Custom Number Array"

    elif source == "events_registrations":
        events = event_manager.get_all_events()
        counts = registration_manager.get_confirmed_counts_map()
        sort_result = bubble_sort_events(
            events,
            sort_by="registrations",
            order=order,
            registration_counts=counts,
            record_steps=True,
        )
        sort_result["input_display"] = ", ".join(f"{e['event_id']} ({counts.get(e['event_id'], 0)})" for e in events)
        sort_result["order"] = order
        sort_result["label"] = "Live Events by Registrations"
        sort_result["sorted_items"] = [f"{e['event_id']} ({counts.get(e['event_id'], 0)})" for e in sort_result["sorted_items"]]

    elif source == "events_name":
        events = event_manager.get_all_events()
        sort_result = bubble_sort_events(events, sort_by="name", order=order, record_steps=True)
        sort_result["input_display"] = ", ".join(e["event_name"] for e in events)
        sort_result["order"] = order
        sort_result["label"] = "Live Events by Name"
        sort_result["sorted_items"] = [e["event_name"] for e in sort_result["sorted_items"]]

    elif source == "students_name":
        students = student_manager.get_all_students()
        sort_result = bubble_sort_students(students, sort_by="name", order=order, record_steps=True)
        sort_result["input_display"] = ", ".join(s["full_name"] for s in students)
        sort_result["order"] = order
        sort_result["label"] = "Live Students by Name"
        sort_result["sorted_items"] = [s["full_name"] for s in sort_result["sorted_items"]]

    return _render_dsa_lab(
        state,
        sort_result=sort_result,
        sort_source=source,
        active_tab="bubble_sort",
    )


# ---------------------------------------------------------------------------
# 9. REPORTS & ANALYTICS
# ---------------------------------------------------------------------------

@app.route("/reports")
def reports():
    data = report_manager.get_full_reports()
    return render_template(
        "reports.html",
        page_title="Reports & Analytics",
        active_page="reports",
        summary=data["summary"],
        waitlist_stats=data["waitlist_stats"],
        event_participation=data["event_participation"],
        student_participation=data["student_participation"],
        popularity=data["popularity"],
    )


# ---------------------------------------------------------------------------
# 10. SETTINGS
# ---------------------------------------------------------------------------

@app.route("/settings", methods=["GET", "POST"])
def settings():
    current = get_settings()

    if request.method == "POST":
        action = request.form.get("action", "save_settings")

        if action == "reset_sample_data":
            seed_sample_data()
            reload_all_managers()
            flash("Sample dataset restored (8 events, 15 students, 17 registrations, 2 active waiting queues).", "success")
            return redirect(url_for("settings"))

        try:
            default_cap = max(1, int(request.form.get("default_max_capacity", 50)))
        except ValueError:
            default_cap = 50
        try:
            max_undo = max(5, min(100, int(request.form.get("max_undo_history", 25))))
        except ValueError:
            max_undo = 25

        updated = {
            "university_name": request.form.get("university_name", current["university_name"]).strip() or current["university_name"],
            "admin_name": request.form.get("admin_name", current["admin_name"]).strip() or current["admin_name"],
            "admin_role": request.form.get("admin_role", current["admin_role"]).strip() or current["admin_role"],
            "admin_email": request.form.get("admin_email", current["admin_email"]).strip() or current["admin_email"],
            "academic_term": request.form.get("academic_term", current["academic_term"]).strip() or current["academic_term"],
            "default_max_capacity": default_cap,
            "max_undo_history": max_undo,
            "auto_promote_waiting_list": request.form.get("auto_promote_waiting_list") == "on",
            "enforce_registration_deadline": request.form.get("enforce_registration_deadline") == "on",
        }
        save_json("settings", updated)
        undo_manager.reload()
        flash("System settings saved successfully.", "success")
        return redirect(url_for("settings"))

    stats = report_manager.get_dashboard_stats()
    return render_template(
        "settings.html",
        page_title="Settings",
        active_page="settings",
        settings=current,
        stats=stats,
        undo_count=undo_manager.size(),
        linked_list_size=event_manager.get_linked_list_size(),
    )


# ---------------------------------------------------------------------------
# ERROR HANDLERS
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def page_not_found(_err):
    flash("The requested page was not found.", "warning")
    return redirect(url_for("dashboard"))


@app.errorhandler(500)
def server_error(_err):
    flash("An unexpected error occurred. Please check your input and try again.", "danger")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
