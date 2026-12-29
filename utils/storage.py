"""
JSON Persistence Utility for EventFlow.

Safely loads and saves application state to JSON files under data/.
Handles missing directories, missing files, empty files, and corrupted JSON
without crashing the Flask server. Uses atomic write-and-replace so files
are never left half-written.
"""

import json
import os
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

FILES = {
    "events": os.path.join(DATA_DIR, "events.json"),
    "students": os.path.join(DATA_DIR, "students.json"),
    "registrations": os.path.join(DATA_DIR, "registrations.json"),
    "waiting_lists": os.path.join(DATA_DIR, "waiting_lists.json"),
    "action_history": os.path.join(DATA_DIR, "action_history.json"),
    "settings": os.path.join(DATA_DIR, "settings.json"),
    "dsa_lab": os.path.join(DATA_DIR, "dsa_lab_state.json"),
}


def ensure_data_dir():
    """Ensure the data/ directory exists."""
    os.makedirs(DATA_DIR, exist_ok=True)


def _clone_default(default):
    """Return a deep copy of simple JSON-compatible default data."""
    return json.loads(json.dumps(default))


def load_json(key, default=None):
    """Load data from a registered JSON file key safely.

    Args:
        key: One of the keys in FILES (e.g., 'events', 'students').
        default: Fallback value if file is missing, empty, or invalid JSON.
    """
    ensure_data_dir()
    if default is None:
        default = []
    path = FILES[key]

    if not os.path.exists(path):
        save_json(key, default)
        return _clone_default(default)

    try:
        with open(path, "r", encoding="utf-8") as file:
            raw = file.read().strip()
            if not raw:
                return _clone_default(default)
            data = json.loads(raw)
            if isinstance(default, list) and not isinstance(data, list):
                return _clone_default(default)
            if isinstance(default, dict) and not isinstance(data, dict):
                return _clone_default(default)
            return data
    except (json.JSONDecodeError, OSError, ValueError):
        return _clone_default(default)


def save_json(key, data):
    """Persist data atomically to its JSON file."""
    ensure_data_dir()
    path = FILES[key]
    directory = os.path.dirname(path)

    fd, temp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(data, tmp_file, indent=2, ensure_ascii=False)
        os.replace(temp_path, path)
        return True
    except OSError:
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        return False


def get_default_settings():
    """Return default system settings."""
    return {
        "university_name": "National University of Technology",
        "admin_name": "Yumna Asad",
        "admin_role": "Event Administrator",
        "admin_email": "admin@eventflow.edu",
        "academic_term": "Spring 2027",
        "default_max_capacity": 50,
        "max_undo_history": 25,
        "auto_promote_waiting_list": True,
        "enforce_registration_deadline": True,
    }


def get_default_dsa_lab_state():
    """Return default interactive sandbox state for the DSA Laboratory page."""
    return {
        "queue": [
            {"id": "S-01", "label": "Ali Raza"},
            {"id": "S-02", "label": "Sara Khan"},
            {"id": "S-03", "label": "Hamza Malik"},
        ],
        "stack": [
            {"label": "Action 3: Registered Sara Khan"},
            {"label": "Action 2: Created AI Workshop"},
            {"label": "Action 1: Added Student Ali Raza"},
        ],
        "linked_list": [
            {"event_id": "101", "event_name": "AI Workshop", "event_date": "2027-01-18", "event_category": "Workshops", "max_capacity": 3},
            {"event_id": "102", "event_name": "Sports Gala", "event_date": "2027-01-24", "event_category": "Sports", "max_capacity": 5},
            {"event_id": "103", "event_name": "Code Sprint", "event_date": "2027-02-02", "event_category": "Technology", "max_capacity": 3},
        ],
        "bubble_sort_input": "40, 10, 30, 20, 50, 15",
        "bubble_sort_order": "asc",
    }


def build_sample_data():
    """Construct realistic university sample dataset for immediate demonstration.

    Includes:
      - 8 Events (covering all statuses & categories, dates in 2027)
      - 15 Students (unique IDs & university registration numbers)
      - 14 Registrations (10 confirmed, 3 waiting across 2 events, 1 cancelled)
      - 2 Events with active FIFO Waiting Lists (EVT-101 and EVT-103)
      - Recent Undo Action Stack history
    """
    events = [
        {
            "event_id": "EVT-101",
            "event_name": "Artificial Intelligence Workshop",
            "event_category": "Workshops",
            "description": "Hands-on workshop exploring modern neural networks, prompt engineering, and applied Python ML pipelines for undergraduates.",
            "event_date": "2027-01-18",
            "event_time": "10:00",
            "location": "Innovation Lab 302, CS Block",
            "max_capacity": 3,
            "registration_deadline": "2027-01-15",
            "status": "Upcoming",
            "created_at": "2026-12-10 09:30:00",
        },
        {
            "event_id": "EVT-102",
            "event_name": "Annual Sports Gala",
            "event_category": "Sports",
            "description": "Inter-departmental athletics, relay races, tug-of-war, and indoor games championship featuring trophies and medals.",
            "event_date": "2027-01-25",
            "event_time": "08:30",
            "location": "Main University Stadium",
            "max_capacity": 6,
            "registration_deadline": "2027-01-22",
            "status": "Upcoming",
            "created_at": "2026-12-11 11:15:00",
        },
        {
            "event_id": "EVT-103",
            "event_name": "Programming Competition",
            "event_category": "Technology",
            "description": "Timed algorithmic problem-solving contest focused on Data Structures, Graph Theory, and Dynamic Programming.",
            "event_date": "2027-02-02",
            "event_time": "13:30",
            "location": "Software Engineering Lab 1",
            "max_capacity": 3,
            "registration_deadline": "2027-01-30",
            "status": "Upcoming",
            "created_at": "2026-12-12 14:00:00",
        },
        {
            "event_id": "EVT-104",
            "event_name": "University Welcome Party",
            "event_category": "Entertainment",
            "description": "Spring semester orientation evening with live student bands, cultural performances, refreshments, and club booths.",
            "event_date": "2027-02-10",
            "event_time": "17:00",
            "location": "Central Auditorium Hall",
            "max_capacity": 12,
            "registration_deadline": "2027-02-07",
            "status": "Upcoming",
            "created_at": "2026-12-13 10:20:00",
        },
        {
            "event_id": "EVT-105",
            "event_name": "Career Development Seminar",
            "event_category": "Seminars",
            "description": "Industry recruiters share practical resume strategies, technical interview tips, and summer internship pathways.",
            "event_date": "2027-02-16",
            "event_time": "11:00",
            "location": "Business School Seminar Hall B",
            "max_capacity": 8,
            "registration_deadline": "2027-02-13",
            "status": "Upcoming",
            "created_at": "2026-12-14 15:45:00",
        },
        {
            "event_id": "EVT-106",
            "event_name": "Cricket Tournament",
            "event_category": "Sports",
            "description": "Annual tape-ball T10 knock-out cricket tournament between engineering, sciences, and management faculties.",
            "event_date": "2026-12-27",
            "event_time": "09:00",
            "location": "North Campus Cricket Ground",
            "max_capacity": 8,
            "registration_deadline": "2027-01-05",
            "status": "Ongoing",
            "created_at": "2026-12-15 08:50:00",
        },
        {
            "event_id": "EVT-107",
            "event_name": "Web Development Bootcamp",
            "event_category": "Education",
            "description": "Two-day intensive bootcamp covering semantic HTML5, modern CSS Grid, Python Flask backends, and REST fundamentals.",
            "event_date": "2027-03-04",
            "event_time": "10:30",
            "location": "Computing Center Lab 204",
            "max_capacity": 5,
            "registration_deadline": "2027-03-01",
            "status": "Upcoming",
            "created_at": "2026-12-18 12:10:00",
        },
        {
            "event_id": "EVT-108",
            "event_name": "Science Exhibition",
            "event_category": "Cultural Events",
            "description": "Annual showcase presenting student robotics, renewable energy prototypes, and interactive physics demonstrations.",
            "event_date": "2026-12-05",
            "event_time": "09:30",
            "location": "Main Exhibition Atrium",
            "max_capacity": 10,
            "registration_deadline": "2026-12-01",
            "status": "Completed",
            "created_at": "2026-11-20 09:00:00",
        },
    ]

    students = [
        {"student_id": "STU-001", "full_name": "Aarav Patel", "email": "aarav.patel@eventflow.edu", "phone": "0300-1012001", "department": "Computer Science", "semester": "4th", "reg_number": "UNI-2025-CS-001", "created_at": "2026-12-01 09:00:00"},
        {"student_id": "STU-002", "full_name": "Zainab Ahmed", "email": "zainab.ahmed@eventflow.edu", "phone": "0301-2023002", "department": "Software Engineering", "semester": "3rd", "reg_number": "UNI-2025-SE-002", "created_at": "2026-12-01 09:15:00"},
        {"student_id": "STU-003", "full_name": "Bilal Hassan", "email": "bilal.hassan@eventflow.edu", "phone": "0302-3034003", "department": "Artificial Intelligence", "semester": "5th", "reg_number": "UNI-2024-AI-003", "created_at": "2026-12-01 09:30:00"},
        {"student_id": "STU-004", "full_name": "Maya Lin", "email": "maya.lin@eventflow.edu", "phone": "0303-4045004", "department": "Data Science", "semester": "4th", "reg_number": "UNI-2025-DS-004", "created_at": "2026-12-02 10:00:00"},
        {"student_id": "STU-005", "full_name": "Omar Farooq", "email": "omar.farooq@eventflow.edu", "phone": "0304-5056005", "department": "Electrical Engineering", "semester": "6th", "reg_number": "UNI-2024-EE-005", "created_at": "2026-12-02 10:20:00"},
        {"student_id": "STU-006", "full_name": "Hira Mansoor", "email": "hira.mansoor@eventflow.edu", "phone": "0305-6067006", "department": "Computer Science", "semester": "2nd", "reg_number": "UNI-2026-CS-006", "created_at": "2026-12-03 11:10:00"},
        {"student_id": "STU-007", "full_name": "Daniel Brooks", "email": "daniel.brooks@eventflow.edu", "phone": "0306-7078007", "department": "Cyber Security", "semester": "5th", "reg_number": "UNI-2024-CY-007", "created_at": "2026-12-03 11:40:00"},
        {"student_id": "STU-008", "full_name": "Fatima Noor", "email": "fatima.noor@eventflow.edu", "phone": "0307-8089008", "department": "Business Administration", "semester": "7th", "reg_number": "UNI-2023-BA-008", "created_at": "2026-12-04 12:00:00"},
        {"student_id": "STU-009", "full_name": "Usman Tariq", "email": "usman.tariq@eventflow.edu", "phone": "0308-9091009", "department": "Software Engineering", "semester": "4th", "reg_number": "UNI-2025-SE-009", "created_at": "2026-12-04 13:15:00"},
        {"student_id": "STU-010", "full_name": "Sofia Rahman", "email": "sofia.rahman@eventflow.edu", "phone": "0309-1112010", "department": "Artificial Intelligence", "semester": "3rd", "reg_number": "UNI-2025-AI-010", "created_at": "2026-12-05 14:00:00"},
        {"student_id": "STU-011", "full_name": "Hamza Qureshi", "email": "hamza.qureshi@eventflow.edu", "phone": "0310-2223011", "department": "Mechanical Engineering", "semester": "6th", "reg_number": "UNI-2024-ME-011", "created_at": "2026-12-05 14:40:00"},
        {"student_id": "STU-012", "full_name": "Nadia Iqbal", "email": "nadia.iqbal@eventflow.edu", "phone": "0311-3334012", "department": "Data Science", "semester": "5th", "reg_number": "UNI-2024-DS-012", "created_at": "2026-12-06 09:50:00"},
        {"student_id": "STU-013", "full_name": "Ethan Miller", "email": "ethan.miller@eventflow.edu", "phone": "0312-4445013", "department": "Computer Science", "semester": "2nd", "reg_number": "UNI-2026-CS-013", "created_at": "2026-12-06 10:30:00"},
        {"student_id": "STU-014", "full_name": "Sana Malik", "email": "sana.malik@eventflow.edu", "phone": "0313-5556014", "department": "Cyber Security", "semester": "3rd", "reg_number": "UNI-2025-CY-014", "created_at": "2026-12-07 15:00:00"},
        {"student_id": "STU-015", "full_name": "Saad Chaudhry", "email": "saad.chaudhry@eventflow.edu", "phone": "0314-6667015", "department": "Business Administration", "semester": "4th", "reg_number": "UNI-2025-BA-015", "created_at": "2026-12-07 16:10:00"},
    ]

    registrations = [
        # EVT-101 (Capacity 3 -> 3 Confirmed + 2 Waiting)
        {"registration_id": "REG-1001", "student_id": "STU-001", "student_name": "Aarav Patel", "email": "aarav.patel@eventflow.edu", "event_id": "EVT-101", "event_name": "Artificial Intelligence Workshop", "registered_at": "2026-12-20 09:10:00", "status": "Confirmed"},
        {"registration_id": "REG-1002", "student_id": "STU-002", "student_name": "Zainab Ahmed", "email": "zainab.ahmed@eventflow.edu", "event_id": "EVT-101", "event_name": "Artificial Intelligence Workshop", "registered_at": "2026-12-20 09:45:00", "status": "Confirmed"},
        {"registration_id": "REG-1003", "student_id": "STU-003", "student_name": "Bilal Hassan", "email": "bilal.hassan@eventflow.edu", "event_id": "EVT-101", "event_name": "Artificial Intelligence Workshop", "registered_at": "2026-12-20 10:15:00", "status": "Confirmed"},
        {"registration_id": "REG-1004", "student_id": "STU-004", "student_name": "Maya Lin", "email": "maya.lin@eventflow.edu", "event_id": "EVT-101", "event_name": "Artificial Intelligence Workshop", "registered_at": "2026-12-20 11:02:00", "status": "Waiting"},
        {"registration_id": "REG-1005", "student_id": "STU-005", "student_name": "Omar Farooq", "email": "omar.farooq@eventflow.edu", "event_id": "EVT-101", "event_name": "Artificial Intelligence Workshop", "registered_at": "2026-12-20 11:30:00", "status": "Waiting"},

        # EVT-103 (Capacity 3 -> 3 Confirmed + 1 Waiting)
        {"registration_id": "REG-1006", "student_id": "STU-006", "student_name": "Hira Mansoor", "email": "hira.mansoor@eventflow.edu", "event_id": "EVT-103", "event_name": "Programming Competition", "registered_at": "2026-12-21 10:00:00", "status": "Confirmed"},
        {"registration_id": "REG-1007", "student_id": "STU-007", "student_name": "Daniel Brooks", "email": "daniel.brooks@eventflow.edu", "event_id": "EVT-103", "event_name": "Programming Competition", "registered_at": "2026-12-21 10:25:00", "status": "Confirmed"},
        {"registration_id": "REG-1008", "student_id": "STU-009", "student_name": "Usman Tariq", "email": "usman.tariq@eventflow.edu", "event_id": "EVT-103", "event_name": "Programming Competition", "registered_at": "2026-12-21 11:05:00", "status": "Confirmed"},
        {"registration_id": "REG-1009", "student_id": "STU-010", "student_name": "Sofia Rahman", "email": "sofia.rahman@eventflow.edu", "event_id": "EVT-103", "event_name": "Programming Competition", "registered_at": "2026-12-21 12:18:00", "status": "Waiting"},

        # Additional confirmed & cancelled across other events
        {"registration_id": "REG-1010", "student_id": "STU-008", "student_name": "Fatima Noor", "email": "fatima.noor@eventflow.edu", "event_id": "EVT-102", "event_name": "Annual Sports Gala", "registered_at": "2026-12-22 09:00:00", "status": "Confirmed"},
        {"registration_id": "REG-1011", "student_id": "STU-011", "student_name": "Hamza Qureshi", "email": "hamza.qureshi@eventflow.edu", "event_id": "EVT-102", "event_name": "Annual Sports Gala", "registered_at": "2026-12-22 09:40:00", "status": "Confirmed"},
        {"registration_id": "REG-1012", "student_id": "STU-012", "student_name": "Nadia Iqbal", "email": "nadia.iqbal@eventflow.edu", "event_id": "EVT-104", "event_name": "University Welcome Party", "registered_at": "2026-12-23 14:20:00", "status": "Confirmed"},
        {"registration_id": "REG-1013", "student_id": "STU-013", "student_name": "Ethan Miller", "email": "ethan.miller@eventflow.edu", "event_id": "EVT-105", "event_name": "Career Development Seminar", "registered_at": "2026-12-24 11:10:00", "status": "Confirmed"},
        {"registration_id": "REG-1014", "student_id": "STU-014", "student_name": "Sana Malik", "email": "sana.malik@eventflow.edu", "event_id": "EVT-107", "event_name": "Web Development Bootcamp", "registered_at": "2026-12-25 13:05:00", "status": "Confirmed"},
        {"registration_id": "REG-1015", "student_id": "STU-015", "student_name": "Saad Chaudhry", "email": "saad.chaudhry@eventflow.edu", "event_id": "EVT-104", "event_name": "University Welcome Party", "registered_at": "2026-12-26 16:00:00", "status": "Cancelled"},
        {"registration_id": "REG-1016", "student_id": "STU-001", "student_name": "Aarav Patel", "email": "aarav.patel@eventflow.edu", "event_id": "EVT-106", "event_name": "Cricket Tournament", "registered_at": "2026-12-26 17:15:00", "status": "Confirmed"},
        {"registration_id": "REG-1017", "student_id": "STU-002", "student_name": "Zainab Ahmed", "email": "zainab.ahmed@eventflow.edu", "event_id": "EVT-108", "event_name": "Science Exhibition", "registered_at": "2026-11-28 10:00:00", "status": "Confirmed"},
    ]

    # FIFO waiting queues ordered front -> rear
    waiting_lists = {
        "EVT-101": [
            {
                "registration_id": "REG-1004",
                "student_id": "STU-004",
                "student_name": "Maya Lin",
                "email": "maya.lin@eventflow.edu",
                "event_id": "EVT-101",
                "event_name": "Artificial Intelligence Workshop",
                "queued_at": "2026-12-20 11:02:00",
                "status": "Waiting",
            },
            {
                "registration_id": "REG-1005",
                "student_id": "STU-005",
                "student_name": "Omar Farooq",
                "email": "omar.farooq@eventflow.edu",
                "event_id": "EVT-101",
                "event_name": "Artificial Intelligence Workshop",
                "queued_at": "2026-12-20 11:30:00",
                "status": "Waiting",
            },
        ],
        "EVT-103": [
            {
                "registration_id": "REG-1009",
                "student_id": "STU-010",
                "student_name": "Sofia Rahman",
                "email": "sofia.rahman@eventflow.edu",
                "event_id": "EVT-103",
                "event_name": "Programming Competition",
                "queued_at": "2026-12-21 12:18:00",
                "status": "Waiting",
            },
        ],
    }

    # LIFO stack stored top -> bottom (index 0 is TOP / most recent action)
    action_history = [
        {
            "action_id": "ACT-003",
            "action_type": "REGISTRATION_CANCELLED",
            "description": "Cancelled registration REG-1015 for Saad Chaudhry (University Welcome Party)",
            "timestamp": "2026-12-26 16:40:00",
            "payload": {
                "registration_id": "REG-1015",
                "student_id": "STU-015",
                "event_id": "EVT-104",
                "previous_status": "Confirmed",
                "promoted_registration_id": None,
            },
        },
        {
            "action_id": "ACT-002",
            "action_type": "REGISTRATION_CONFIRMED",
            "description": "Registered Sana Malik (STU-014) for Web Development Bootcamp",
            "timestamp": "2026-12-25 13:05:00",
            "payload": {
                "registration_id": "REG-1014",
                "student_id": "STU-014",
                "event_id": "EVT-107",
            },
        },
        {
            "action_id": "ACT-001",
            "action_type": "REGISTRATION_WAITING",
            "description": "Queued Sofia Rahman (STU-010) for Programming Competition",
            "timestamp": "2026-12-21 12:18:00",
            "payload": {
                "registration_id": "REG-1009",
                "student_id": "STU-010",
                "event_id": "EVT-103",
            },
        },
    ]

    return {
        "events": events,
        "students": students,
        "registrations": registrations,
        "waiting_lists": waiting_lists,
        "action_history": action_history,
        "settings": get_default_settings(),
        "dsa_lab": get_default_dsa_lab_state(),
    }


def seed_sample_data():
    """Write the complete realistic sample dataset to all JSON files."""
    ensure_data_dir()
    dataset = build_sample_data()
    for key, value in dataset.items():
        save_json(key, value)
    return dataset


def ensure_storage_ready():
    """Initialize data/ with sample data on first run only."""
    ensure_data_dir()
    core_missing = not os.path.exists(FILES["events"]) and not os.path.exists(FILES["students"])
    if core_missing:
        seed_sample_data()
    else:
        # Ensure individual missing optional files exist safely without wiping user data
        defaults = {
            "events": [],
            "students": [],
            "registrations": [],
            "waiting_lists": {},
            "action_history": [],
            "settings": get_default_settings(),
            "dsa_lab": get_default_dsa_lab_state(),
        }
        for key, default in defaults.items():
            if not os.path.exists(FILES[key]):
                save_json(key, default)
