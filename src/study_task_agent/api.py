from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from study_task_agent import db
from study_task_agent.agent import run

app = FastAPI(title="Study Task Agent")
PAGE = Path(__file__).resolve().parents[2] / "web" / "index.html"


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=500)


@app.get("/")
def home():
    return FileResponse(PAGE)


@app.get("/tasks")
def tasks() -> list[dict]:
    return db.all_tasks()


@app.get("/tool-calls")
def tool_calls() -> list[dict]:
    return db.recent_tool_calls()


@app.post("/chat")
def chat(request: ChatRequest) -> dict:
    return run(request.message)