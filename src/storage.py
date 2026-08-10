"""SQLite storage helpers for activities, students, and registrations."""

from pathlib import Path
import sqlite3


BASE_DIR = Path(__file__).parent
DATABASE_PATH = BASE_DIR / "activities.db"

DEFAULT_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"],
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"],
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"],
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"],
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"],
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"],
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"],
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"],
    },
}


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection configured for named-column access."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    """Create tables and seed the database the first time the app starts."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL,
                schedule TEXT NOT NULL,
                max_participants INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                email TEXT PRIMARY KEY
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS registrations (
                activity_id INTEGER NOT NULL,
                student_email TEXT NOT NULL,
                PRIMARY KEY (activity_id, student_email),
                FOREIGN KEY (activity_id) REFERENCES activities (id),
                FOREIGN KEY (student_email) REFERENCES students (email)
            )
            """
        )

        activity_count = connection.execute(
            "SELECT COUNT(*) FROM activities"
        ).fetchone()[0]
        if activity_count == 0:
            _seed_database(connection)


def _seed_database(connection: sqlite3.Connection) -> None:
    for name, details in DEFAULT_ACTIVITIES.items():
        cursor = connection.execute(
            """
            INSERT INTO activities (name, description, schedule, max_participants)
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                details["description"],
                details["schedule"],
                details["max_participants"],
            ),
        )
        activity_id = cursor.lastrowid
        for email in details["participants"]:
            connection.execute(
                "INSERT OR IGNORE INTO students (email) VALUES (?)",
                (email,),
            )
            connection.execute(
                """
                INSERT INTO registrations (activity_id, student_email)
                VALUES (?, ?)
                """,
                (activity_id, email),
            )


def list_activities() -> dict[str, dict[str, object]]:
    """Return activities in the shape expected by the current API."""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                activities.id,
                activities.name,
                activities.description,
                activities.schedule,
                activities.max_participants,
                registrations.student_email
            FROM activities
            LEFT JOIN registrations ON registrations.activity_id = activities.id
            ORDER BY activities.name, registrations.student_email
            """
        ).fetchall()

    activities: dict[str, dict[str, object]] = {}
    for row in rows:
        name = row["name"]
        if name not in activities:
            activities[name] = {
                "description": row["description"],
                "schedule": row["schedule"],
                "max_participants": row["max_participants"],
                "participants": [],
            }
        if row["student_email"] is not None:
            activities[name]["participants"].append(row["student_email"])

    return activities


def get_activity(activity_name: str) -> dict[str, object] | None:
    """Return one activity with its participants, or None when absent."""
    activities = list_activities()
    return activities.get(activity_name)


def register_student(activity_name: str, email: str) -> bool:
    """Persist a registration and return False if it already exists."""
    with get_connection() as connection:
        activity_row = connection.execute(
            "SELECT id FROM activities WHERE name = ?",
            (activity_name,),
        ).fetchone()
        if activity_row is None:
            raise KeyError(activity_name)

        existing = connection.execute(
            """
            SELECT 1
            FROM registrations
            WHERE activity_id = ? AND student_email = ?
            """,
            (activity_row["id"], email),
        ).fetchone()
        if existing is not None:
            return False

        connection.execute(
            "INSERT OR IGNORE INTO students (email) VALUES (?)",
            (email,),
        )
        connection.execute(
            """
            INSERT INTO registrations (activity_id, student_email)
            VALUES (?, ?)
            """,
            (activity_row["id"], email),
        )
        return True


def unregister_student(activity_name: str, email: str) -> bool:
    """Delete a registration and return False if it does not exist."""
    with get_connection() as connection:
        activity_row = connection.execute(
            "SELECT id FROM activities WHERE name = ?",
            (activity_name,),
        ).fetchone()
        if activity_row is None:
            raise KeyError(activity_name)

        deleted = connection.execute(
            """
            DELETE FROM registrations
            WHERE activity_id = ? AND student_email = ?
            """,
            (activity_row["id"], email),
        )
        return deleted.rowcount > 0