# Study Task Agent

Talk to a small AI assistant in plain English and it **does things for you**: it adds tasks, lists them and marks them done in a real database. You can watch every step it takes.

![Study Task Agent screenshot](docs/screenshot.png)

*Left: the chat. Under each reply you can see which tools the assistant used. Right: the tasks and the tool calls, read live from the database.*

---

## What is this, in simple words?

A normal chatbot can only **talk**. This one can also **act**.

Think of a manager with a toolbox. You say "add a task to learn Python", and the manager does not just say "sure!". They pick the right tool from the toolbox (`add_task`), use it, look at what happened ("Task 4 added") and then tell you.

That is the whole idea of **tool calling**, and an assistant that picks tools by itself and uses them in a loop is called an **agent**.

---

## What can it do?

| Tool | What it does | Example you can say |
|---|---|---|
| `get_today` | Gets today's date | "Add a task due tomorrow" (it needs the date first) |
| `add_task` | Saves a new task | "Add a high priority task to revise RAG notes" |
| `list_tasks` | Shows your open or finished tasks | "What tasks do I have?" |
| `complete_task` | Marks a task as done | "Mark the RAG notes task as done" |

Every tool call is also saved in a `tool_calls` table, so you can always see what the assistant did and when.

---

## How one request works

![The agent loop](docs/agent-loop.png)

The model does not answer in one step. It works in a **loop**:

1. It reads your message and decides what to do next.
2. If a tool would help, it calls one.
3. It reads the tool's result.
4. It decides again, until nothing is left to do, and then writes the final reply.

**Example:** "Add a task to learn Python by Sunday"

| Step | Who | What happens |
|---|---|---|
| 1 | Model | "I need today's date to work out Sunday" → calls `get_today` |
| 2 | Tool | Returns `2026-11-29` |
| 3 | Model | "Now I can save it" → calls `add_task` |
| 4 | Tool | Saves the row in Neon, returns `Task 4 added` |
| 5 | Model | Writes: "The task has been added." |

### When a tool fails, the model can recover

In the screenshot, the second answer shows this. The assistant called `list_tasks` with a wrong argument. The tool did not crash. It **returned an error message**, the model read it, and tried again with different arguments, and then it succeeded.

This is why tools in this project return messages instead of raising errors: the model can read a message and fix its mistake, but an exception would just stop the run.

---

## How the pieces fit together

![Architecture](docs/architecture.png)

| Piece | Job |
|---|---|
| `web/index.html` | The page: chat box, task table, tool-call table |
| `api.py` | Receives requests from the page and calls the agent or the database |
| `agent.py` | Creates the agent (model + tools + instructions) and returns the reply with its steps |
| `tools.py` | The four tools, each one a Python function the model may call |
| `db.py` | The database connection pool and the read helpers for the page |
| Neon Postgres | Stores tasks and the tool-call log |
| LangSmith | Records every model call and tool call so you can inspect them |

---

## Tech stack

| Tool | Used for |
|---|---|
| Python 3.12 + [uv](https://docs.astral.sh/uv/) | Language and dependencies |
| FastAPI + Uvicorn | Web server and API |
| LangChain `create_agent` + OpenAI `gpt-4o-mini` | The agent and its tool-calling loop |
| Pydantic | Checking the inputs the model sends to tools |
| Neon (hosted Postgres) + psycopg | Storing tasks and the tool-call log |
| LangSmith | Tracing |
| Plain HTML + JavaScript | The user interface |

---

## Project structure

```
study-task-agent/
├── src/
│   └── study_task_agent/
│       ├── __init__.py
│       ├── api.py        # web routes
│       ├── agent.py      # the agent and run()
│       ├── tools.py      # the four tools
│       └── db.py         # connection pool + read helpers
├── web/
│   └── index.html        # the page
├── docs/                 # images used in this README
├── schema.sql            # creates the two tables
├── pyproject.toml        # dependencies
├── uv.lock               # exact versions
├── .env.example          # names of the settings you must provide
└── README.md
```

### Database tables

| Table | One row is | Main columns |
|---|---|---|
| `tasks` | One task | `title`, `due_date`, `priority` (low/medium/high), `status` (open/done), `created_at`, `completed_at` |
| `tool_calls` | One tool call by the agent | `tool_name`, `arguments` (JSON), `result`, `ok` (true/false), `at` |

---

## Getting started

### Before you begin

You need:

- [uv](https://docs.astral.sh/uv/) installed (`uv --version` should work)
- A free [Neon](https://neon.tech) Postgres database
- An [OpenAI](https://platform.openai.com) API key
- A free [LangSmith](https://smith.langchain.com) account and API key

### 1. Get the code and install packages

```bash
git clone <your-repo-url>
cd study-task-agent
uv sync
```

### 2. Add your settings

```bash
cp .env.example .env
```

Open `.env` and fill in the values:

```
DATABASE_URL=postgresql://...your Neon connection string...
OPENAI_API_KEY=sk-...
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_PROJECT=study-task-agent
LANGSMITH_AGENT_ENVIRONMENT=local
```

> **Never commit `.env`.** It contains secrets and is listed in `.gitignore`.

### 3. Create the tables

Open the Neon **SQL Editor**, paste the contents of `schema.sql`, and run it once.

### 4. Start the app

```bash
uv run uvicorn study_task_agent.api:app --reload --port 8002
```

Open **http://localhost:8002**. Stop the server with **Ctrl+C**.

### Or try it from the terminal, without the page

```bash
uv run python -m study_task_agent.agent "Add a high priority task to revise RAG notes by Sunday"
```

It prints each tool the agent chose (`->`), what the tool returned (`<-`), and then the final reply.

---

## Things to try

Click the example chips on the page, or type:

| Say this | Expect these tool calls |
|---|---|
| What tasks do I have? | `list_tasks` |
| Add a high priority task to revise RAG notes by Sunday | `get_today` → `add_task` |
| Mark the RAG notes task as done | `list_tasks` → `complete_task` |
| Add a task called Study on 2026-02-31 | `add_task` returns "Invalid date" and the model explains |
| Add a task to learn Python | `add_task` with no due date |

---

## See what happened

**On the page:** the grey box under each reply shows the tools used, and the two tables on the right are read from the database after every message.

**In Neon**, run these in the SQL Editor:

```sql
SELECT * FROM tasks ORDER BY id;

SELECT at, tool_name, arguments, result, ok
FROM tool_calls ORDER BY at DESC;

SELECT * FROM tool_calls WHERE ok = false;   -- only the failed calls
```

**In LangSmith** (project `study-task-agent`): every request is a trace. Open one to see each model call and each tool call, with inputs, outputs, time and cost.

---

## Key ideas this project teaches

| Idea | Where to see it |
|---|---|
| **Tool calling**: the model chooses a function and its arguments | The steps under each reply |
| **The agent loop**: decide, call a tool, read the result, decide again | `create_agent` in `agent.py` |
| **Tool inputs are validated** | Pydantic models such as `AddTaskInput` in `tools.py` |
| **Tools return messages, not errors** | "Invalid date" and "No open task with id 2." in `tools.py` |
| **The model cannot know today's date** | That is why `get_today` exists |
| **`temperature=0`** makes tool choices repeatable | `ChatOpenAI(...)` in `agent.py` |
| **Everything is logged** | The `tool_calls` table and LangSmith |

---

## Known limitations

This is a learning project, so some things are intentionally simple:

- **No memory between messages.** Each message is handled alone. "Mark it as done" will not work, but "Mark the RAG notes task as done" does, because the agent looks up the id itself.
- **Date maths by the model can be wrong.** `get_today` gives the date, and the model works out "Sunday" itself, which language models do unreliably. A safer design is a tool that does the calculation in code.
- **Duplicates are allowed.** Asking twice adds two tasks with the same title.
- **No login.** Everyone who opens the page shares the same task list.
- **Your messages leave your machine.** They are sent to OpenAI, and traces go to LangSmith.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Failed to spawn: uvicorn` | Not installed yet. Run `uv add fastapi "uvicorn[standard]"` |
| `Address already in use` | Another server holds the port. Run `kill -9 $(lsof -ti :8002)` or use another `--port` |
| Tables on the page are empty and the log says `no attribute 'all_tasks'` | `db.py` is missing the two read helpers. Add `all_tasks` and `recent_tool_calls` |
| The assistant just greets you and calls no tool | In `agent.py`, `agent.invoke` needs the key `"messages"` (with an **s**), not `"message"` |
| `relation "tasks" does not exist` | Run `schema.sql` in Neon |
| `KeyError: 'DATABASE_URL'` | `.env` is missing or the name is misspelled |
| `zsh: no matches found: uvicorn[standard]` | Put quotes around packages with brackets |

---

## Ideas to extend it

| Version | Adds |
|---|---|
| **Memory** | Remember the conversation per user (`InMemorySaver`, then the Postgres checkpointer) |
| **Safer dates** | A tool that turns "Sunday" or "next Friday" into a date in code |
| **Search your notes** | Add the study-notes RAG app as a `search_notes` tool |
| **Approval step** | Ask before doing anything risky, such as deleting tasks |
| **Evals** | Test that the right tool is chosen for a set of example messages |
| **Login** | Give each user their own tasks |

---

## Security notes

- Keep secrets in `.env` only. Commit `.env.example` with empty values.
- Tool inputs from the model are validated, but never treat model output as trusted.
- Everything the assistant stores is visible in the `tool_calls` table, which is useful for debugging and should be protected in a real system.
