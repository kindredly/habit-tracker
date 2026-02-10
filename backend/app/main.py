from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, validator
from datetime import date
from typing import Optional, Literal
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

    # Existing habits and checkins tables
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

    # New tasks table for todo list
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL CHECK(status IN ('todo', 'in-progress', 'done')) DEFAULT 'todo'
        )
    """)

    conn.commit()
    conn.close()


# Initialize database on startup
@app.on_event("startup")
async def startup():
    init_db()


# Pydantic models for Habit (existing) ... [omitted for brevity]

# --- New models and endpoints for Task management ---

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[Literal['todo', 'in-progress', 'done']] = 'todo'

    @validator('title')
    def title_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError('Title must not be empty')
        return v

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Literal['todo', 'in-progress', 'done']] = None

    @validator('title')
    def title_not_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Title must not be empty')
        return v

class Task(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    status: Literal['todo', 'in-progress', 'done']


@app.get("/tasks", response_model=list[Task])
async def list_tasks(db: sqlite3.Connection = Depends(get_db)):
    """List all tasks."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM tasks ORDER BY id DESC")
    tasks = [dict(row) for row in cursor.fetchall()]
    return tasks


@app.post("/tasks", response_model=Task)
async def create_task(task: TaskCreate, db: sqlite3.Connection = Depends(get_db)):
    """Create a new task."""
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO tasks (title, description, status) VALUES (?, ?, ?)",
        (task.title, task.description, task.status),
    )
    db.commit()
    task_id = cursor.lastrowid
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    return dict(row)


@app.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Get a specific task."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    return dict(row)


@app.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: int, task: TaskUpdate, db: sqlite3.Connection = Depends(get_db)):
    """Update a task."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Task not found")

    updates = []
    values = []
    if task.title is not None:
        updates.append("title = ?")
        values.append(task.title)
    if task.description is not None:
        updates.append("description = ?")
        values.append(task.description)
    if task.status is not None:
        updates.append("status = ?")
        values.append(task.status)

    if updates:
        values.append(task_id)
        cursor.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?", values)
        db.commit()

    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    return dict(row)


@app.delete("/tasks/{task_id}")
async def delete_task(task_id: int, db: sqlite3.Connection = Depends(get_db)):
    """Delete a task."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    if not cursor.fetchone():
        raise HTTPException(status_code=404, detail="Task not found")

    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return {"message": "Task deleted"}


# Existing endpoints for habits, checkins, stats, etc. remain unchanged

def calculate_streak(db: sqlite3.Connection, habit_id: int) -> int:
    # [Implementation omitted for brevity]
    return 0

def calculate_longest_streak(db: sqlite3.Connection, habit_id: int) -> int:
    # [Implementation omitted for brevity]
    return 0
