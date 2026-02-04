from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import date
from typing import Optional
import sqlite3
import os

app = FastAPI(title="Habit Tracker API", version="1.0.0")

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Database setup
DB_PATH = os.environ.get("DATABASE_PATH", "habits.db")


def get_db():
    """Get database connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    """Initialize database tables."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            frequency TEXT NOT NULL DEFAULT 'daily',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            archived BOOLEAN DEFAULT FALSE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            date DATE NOT NULL,
            completed BOOLEAN DEFAULT TRUE,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (habit_id) REFERENCES habits(id),
            UNIQUE(habit_id, date)
        )
    """)

    conn.commit()
    conn.close()


# Initialize database on startup
@app.on_event("startup")
async def startup():
    init_db()


# Pydantic models
class HabitCreate(BaseModel):
    name: str
    description: Optional[str] = None
    frequency: str = "daily"


class HabitUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    frequency: Optional[str] = None
    archived: Optional[bool] = None


class Habit(BaseModel):
    id: int
    name: str
    description: Optional[str]
    frequency: str
    created_at: str
    archived: bool
    current_streak: int = 0


class CheckinCreate(BaseModel):
    habit_id: int
    date: date
    completed: bool = True
    notes: Optional[str] = None


class Checkin(BaseModel):
    id: int
    habit_id: int
    date: date
    completed: bool
    notes: Optional[str]
    created_at: str


class HabitStats(BaseModel):
    habit_id: int
    habit_name: str
    total_checkins: int
    completed_checkins: int
    completion_rate: float
    current_streak: int
    longest_streak: int


# Health check
@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


# Habit endpoints
@app.get("/habits", response_model=list[Habit])
async def list_habits(
    include_archived: bool = False, db: sqlite3.Connection = Depends(get_db)
):
    """List all habits."""
    cursor = db.cursor()
    if include_archived:
        cursor.execute("SELECT * FROM habits ORDER BY created_at DESC")
    else:
        cursor.execute(
            "SELECT * FROM habits WHERE archived = FALSE ORDER BY created_at DESC"
        )

    habits = []
    for row in cursor.fetchall():
        habit = dict(row)
        habit["current_streak"] = calculate_streak(db, habit["id"])
        habits.append(habit)

    return habits


@app.post("/habits", response_model=Habit)
async def create_habit(habit: HabitCreate, db: sqlite3.Connection = Depends(get_db)):
    """Create a new habit."""
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO habits (name, description, frequency) VALUES (?, ?, ?)",
        (habit.name, habit.description, habit.frequency),
    )
    db.commit()

    habit_id = cursor.lastrowid
    cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    row = cursor.fetchone()
    result = dict(row)
    result["current_streak"] = 0
    return result


@app.get("/habits/{habit_id}", response_model=Habit)
async def get_habit(habit_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Get a specific habit."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    row = cursor.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="Habit not found")

    result = dict(row)
    result["current_streak"] = calculate_streak(db, habit_id)
    return result


@app.put("/habits/{habit_id}", response_model=Habit)
async def update_habit(
    habit_id: int, habit: HabitUpdate, db: sqlite3.Connection = Depends(get_db)
):
    """Update a habit."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Habit not found")

    updates = []
    values = []
    if habit.name is not None:
        updates.append("name = ?")
        values.append(habit.name)
    if habit.description is not None:
        updates.append("description = ?")
        values.append(habit.description)
    if habit.frequency is not None:
        updates.append("frequency = ?")
        values.append(habit.frequency)
    if habit.archived is not None:
        updates.append("archived = ?")
        values.append(habit.archived)

    if updates:
        values.append(habit_id)
        cursor.execute(f"UPDATE habits SET {', '.join(updates)} WHERE id = ?", values)
        db.commit()

    cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    row = cursor.fetchone()
    result = dict(row)
    result["current_streak"] = calculate_streak(db, habit_id)
    return result


@app.delete("/habits/{habit_id}")
async def delete_habit(habit_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Delete a habit."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Habit not found")

    cursor.execute("DELETE FROM checkins WHERE habit_id = ?", (habit_id,))
    cursor.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
    db.commit()

    return {"message": "Habit deleted"}


# Checkin endpoints
@app.get("/checkins", response_model=list[Checkin])
async def list_checkins(
    habit_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: sqlite3.Connection = Depends(get_db),
):
    """List checkins with optional filters."""
    cursor = db.cursor()
    query = "SELECT * FROM checkins WHERE 1=1"
    params = []

    if habit_id:
        query += " AND habit_id = ?"
        params.append(habit_id)
    if start_date:
        query += " AND date >= ?"
        params.append(start_date.isoformat())
    if end_date:
        query += " AND date <= ?"
        params.append(end_date.isoformat())

    query += " ORDER BY date DESC"
    cursor.execute(query, params)

    return [dict(row) for row in cursor.fetchall()]


@app.post("/checkins", response_model=Checkin)
async def create_checkin(
    checkin: CheckinCreate, db: sqlite3.Connection = Depends(get_db)
):
    """Create or update a checkin for a habit on a specific date."""
    cursor = db.cursor()

    # Verify habit exists
    cursor.execute("SELECT * FROM habits WHERE id = ?", (checkin.habit_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Habit not found")

    # Upsert checkin
    cursor.execute(
        """
        INSERT INTO checkins (habit_id, date, completed, notes)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(habit_id, date) DO UPDATE SET
            completed = excluded.completed,
            notes = excluded.notes
    """,
        (checkin.habit_id, checkin.date.isoformat(), checkin.completed, checkin.notes),
    )
    db.commit()

    cursor.execute(
        "SELECT * FROM checkins WHERE habit_id = ? AND date = ?",
        (checkin.habit_id, checkin.date.isoformat()),
    )
    return dict(cursor.fetchone())


@app.delete("/checkins/{checkin_id}")
async def delete_checkin(checkin_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Delete a checkin."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM checkins WHERE id = ?", (checkin_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Checkin not found")

    cursor.execute("DELETE FROM checkins WHERE id = ?", (checkin_id,))
    db.commit()

    return {"message": "Checkin deleted"}


# Stats endpoints
@app.get("/habits/{habit_id}/stats", response_model=HabitStats)
async def get_habit_stats(habit_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Get statistics for a habit."""
    cursor = db.cursor()

    cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
    habit = cursor.fetchone()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    cursor.execute(
        """
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN completed THEN 1 ELSE 0 END) as completed
        FROM checkins WHERE habit_id = ?
    """,
        (habit_id,),
    )
    stats = cursor.fetchone()

    total = stats["total"] or 0
    completed = stats["completed"] or 0
    completion_rate = (completed / total * 100) if total > 0 else 0

    current_streak = calculate_streak(db, habit_id)
    longest_streak = calculate_longest_streak(db, habit_id)

    return HabitStats(
        habit_id=habit_id,
        habit_name=habit["name"],
        total_checkins=total,
        completed_checkins=completed,
        completion_rate=round(completion_rate, 1),
        current_streak=current_streak,
        longest_streak=longest_streak,
    )


def calculate_streak(db: sqlite3.Connection, habit_id: int) -> int:
    """Calculate current streak for a habit."""
    cursor = db.cursor()
    cursor.execute(
        """
        SELECT date FROM checkins 
        WHERE habit_id = ? AND completed = TRUE
        ORDER BY date DESC
    """,
        (habit_id,),
    )

    rows = cursor.fetchall()
    if not rows:
        return 0

    streak = 0
    today = date.today()
    expected_date = today

    for row in rows:
        checkin_date = date.fromisoformat(row["date"])

        # Allow for today or yesterday to start the streak
        if streak == 0 and (
            checkin_date == today
            or checkin_date == date.fromordinal(today.toordinal() - 1)
        ):
            streak = 1
            expected_date = date.fromordinal(checkin_date.toordinal() - 1)
        elif checkin_date == expected_date:
            streak += 1
            expected_date = date.fromordinal(expected_date.toordinal() - 1)
        else:
            break

    return streak


def calculate_longest_streak(db: sqlite3.Connection, habit_id: int) -> int:
    """Calculate longest streak for a habit."""
    cursor = db.cursor()
    cursor.execute(
        """
        SELECT date FROM checkins 
        WHERE habit_id = ? AND completed = TRUE
        ORDER BY date ASC
    """,
        (habit_id,),
    )

    rows = cursor.fetchall()
    if not rows:
        return 0

    longest = 1
    current = 1
    prev_date = date.fromisoformat(rows[0]["date"])

    for row in rows[1:]:
        checkin_date = date.fromisoformat(row["date"])
        if checkin_date == date.fromordinal(prev_date.toordinal() + 1):
            current += 1
            longest = max(longest, current)
        else:
            current = 1
        prev_date = checkin_date

    return longest
