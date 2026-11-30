from datetime import date
from typing import Literal
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from study_task_agent.db import pool
from psycopg.types.json import Jsonb
from study_task_agent.db import pool

def _log(tool_name: str, arguments: dict, result: str, ok:bool = True) -> None:
    """Record every tool call in the tool_calls table."""
    with pool.connection() as connect:
        connect.execute(
          "INSERT INTO tool_calls (tool_name, arguments, result, ok) VALUES (%s, %s, %s, %s)",
            (tool_name, Jsonb(arguments), result, ok),  
        )
# ---------- 1. get_today ----------

@tool
def get_today() -> str:
    """Get today's date as YYYY-MM-DD. Call this whenever the user says today, tomorrow, Sunday, next week, etc."""
    result = date.today().isoformat()
    _log("get_today", {}, result)
    return result

# ---------- 2. add_task ----------

class AddTaskInput(BaseModel):

    title: str = Field(description="Short task title", min_length=3)
    due_date: str | None = Field(
        default=None,
        description="Due Date as YYYY-MM-DD, or null if there is none",
        pattern="^\d{4}-\d{2}-\d{2}$",
    )
    priority: Literal["low", "medium", "high"] = Field(default="medium", description="Task priority")

@tool(args_schema=AddTaskInput)
def add_task(title: str, due_date: str | None = None, priority: str = "medium") -> str:
    """Add a new study task. If the user gives a relative date, call get_today first."""
    args = {"title": title, "due_date": due_date, "priority": priority}
    try:
        due = date.fromisoformat(due_date) if due_date else None
    except ValueError:
        result = f"Invalid date: {due_date}"
        _log("add_task", args, result, ok=False)

    with pool.connection() as connect:
        task_id = connect.execute(
           "INSERT INTO tasks (title, due_date, priority) VALUES (%s, %s, %s) RETURNING id",
            (title, due, priority),
        ).fetchone()[0]
    result = f"Task {task_id} added: {title} (due {due_date or 'no date'}, {priority})"
    _log("add_task", args, result)
    return result

@tool
def list_tasks(status: Literal["low", "medium", "high"] = "open") -> str:
    """List tasks, soonest due first. Use status 'open' for pending tasks and 'done' for finished ones."""
    with pool.connection() as connect:
        rows = connect.execute(
        """
            SELECT id, title, due_date, priority
            FROM tasks
            WHERE status = %s
            ORDER BY due_date NULLS LAST, id
            """,
            (status,),
        ).fetchall()
    if rows:
        result = "\n".join(f"{r[0]}. {r[1]} (due {r[2] or 'no date'}, {r[3]})" for r in rows)
    _log("list_tasks", {"status": status}, result)
    return result

# ---------- 4. complete_task ----------

def complete_task(task_id: int) -> str:
    """Mark an open task as done by its id. If you do not know the id, call list_tasks first."""
    with pool.connection() as conn:
        row = conn.execute(
            """
            UPDATE tasks SET status = 'done', completed_at = now()
            WHERE id = %s AND status = 'open'
            RETURNING title
            """,
            (task_id,),
        ).fetchone()
    result = f"Task {task_id} marked done: {row[0]}" if row else f"No open task with id {task_id}."
    _log("complete_task", {"task_id": task_id}, result, ok=row is not None)
    return result

TOOLS = [get_today, add_task, list_tasks, complete_task]