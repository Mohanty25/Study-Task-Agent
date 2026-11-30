import os
from dotenv import load_dotenv
from psycopg_pool import ConnectionPool

load_dotenv()
pool = ConnectionPool(os.environ["DATABASE_URL"], min_size=1, max_size=3, open=True)

def all_tasks() -> list[dict]:
    with pool.connection() as conn:
        rows = conn.execute(
            """
            SELECT id, title, due_date, priority, status
            FROM tasks
            ORDER BY (status = 'done'), due_date NULLS LAST, id
            """
        ).fetchall()
    return [
        {"id": r[0], "title": r[1], "due_date": str(r[2]) if r[2] else None, "priority": r[3], "status": r[4]}
        for r in rows
    ]


def recent_tool_calls(limit: int = 10) -> list[dict]:
    with pool.connection() as conn:
        rows = conn.execute(
            "SELECT at, tool_name, arguments, result, ok FROM tool_calls ORDER BY at DESC LIMIT %s",
            (limit,),
        ).fetchall()
    return [
        {"at": str(r[0])[:19], "tool": r[1], "arguments": r[2], "result": r[3], "ok": r[4]}
        for r in rows
    ]