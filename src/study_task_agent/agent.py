import sys

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langsmith import traceable

from study_task_agent.tools import TOOLS

load_dotenv()
SYSTEM_PROMPT = (
    "You are a study task assistant. "
    "Always call get_today before turning a relative date (tomorrow, Sunday, next week) into a date. "
    "Never invent task ids: call list_tasks first if you do not know the id. "
    "If a tool returns an error message, fix the arguments and retry once, or explain the problem. "
    "Keep replies short."
)
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)

agent = create_agent(model=model, tools=TOOLS, system_prompt=SYSTEM_PROMPT)

@traceable(run_type="chain", name="task_agent_chat")
def ask(message: str) -> dict:
    return agent.invoke({
        "messages": [{
            "role": "user",
            "content": message
        }]
    })

def run(message: str)-> dict:
    """Run the agent and return the reply plus the tool steps, ready for JSON."""
    result = ask(message)

    steps = []
    waiting = {}
    for m in result["messages"]:
        kind = type(m).__name__
        if kind == "AIMessage" and m.tool_calls:   # the model chose tools
            for call in m.tool_calls:
                step = {"tool": call["name"], "args": call["args"], "result": None}
                waiting[call["id"]] = step
                steps.append(step)
        elif kind == "ToolMessage":                # a tool answered
            step = waiting.get(m.tool_call_id)
            if step:
                step["result"] = m.content

    return {"reply": result["messages"][-1].content, "steps": steps}

def main() -> None:
    message = " ".join(sys.argv[1:]) or "What tasks do I have?"
    out = run(message)
    for s in out["steps"]:
        print(f"  -> {s['tool']}({s['args']})")
        print(f"  <- {s['result']}")
    print("\n" + out["reply"])


if __name__ == "__main__":
    main()