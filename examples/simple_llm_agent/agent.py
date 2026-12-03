"""Smallest real AI agent (OpenAI tool calling, no framework) + AgentCrash.

Run:
    python agent.py

If OPENAI_API_KEY is missing, a local mock LLM is used so you can test
instrumentation, breakpoints and the dashboard for free.
"""

import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sdk"))

from agentcrash import AgentCrash, price_usage  # noqa: E402
from tools import calculator, get_current_time, read_file  # noqa: E402

load_dotenv()

MODEL = "gpt-4o-mini"
API_KEY = os.getenv("OPENAI_API_KEY")
USE_MOCK = os.getenv("AGENT_MOCK", "0") == "1" or not API_KEY


# ---------------------------------------------------------------------------
# Local mock LLM (same shape as the OpenAI response object)
# ---------------------------------------------------------------------------
def _call(name, args, call_id):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=json.dumps(args)),
    )


class MockCompletions:
    def create(self, model, messages, tools, tool_choice):
        user_text = ""
        has_tool_result = False
        for message in messages:
            role = getattr(message, "role", None)
            if isinstance(message, dict):
                role = message.get("role")
                content = message.get("content", "")
            else:
                content = getattr(message, "content", "") or ""
            if role == "user":
                user_text = content
            if role == "tool":
                has_tool_result = True

        if not has_tool_result:
            lowered = user_text.lower()
            if "read" in lowered or "notes" in lowered or "file" in lowered:
                call = _call("read_file", {"filename": "notes.txt"}, "call_1")
            elif "time" in lowered:
                call = _call("get_current_time", {}, "call_2")
            else:
                match = re.findall(r"[\d\s+\-*/().]+", user_text)
                expression = max(match, key=len).strip() if match else "25 * 17"
                call = _call("calculator", {"expression": expression}, "call_3")
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[call]))],
                usage=SimpleNamespace(prompt_tokens=120, completion_tokens=40),
            )

        tool_result = ""
        for message in reversed(messages):
            if isinstance(message, dict) and message.get("role") == "tool":
                tool_result = message.get("content", "")
                break
        answer = f"Done. The tool returned: {tool_result}"
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=answer, tool_calls=[]))],
            usage=SimpleNamespace(prompt_tokens=180, completion_tokens=60),
        )


if USE_MOCK:
    print("[AgentCrash] Using local mock LLM — no API key needed.")
    client = SimpleNamespace(chat=SimpleNamespace(completions=MockCompletions()))
else:
    from openai import OpenAI

    client = OpenAI(api_key=API_KEY)


# ---------------------------------------------------------------------------
# 1. Tool schemas (unchanged from your example)
# ---------------------------------------------------------------------------
tools = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Calculate a mathematical expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "e.g. 25 * 17"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current local time.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file from the project directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string", "description": "Name of the text file"}
                },
                "required": ["filename"],
            },
        },
    },
]

available_functions = {
    "calculator": calculator,
    "get_current_time": get_current_time,
    "read_file": read_file,
}


def _content(message):
    if isinstance(message, dict):
        return message.get("content")
    return getattr(message, "content", None)


def run_agent(user_message):
    # AgentCrash: start ONE run for this conversation.
    ac = AgentCrash(agent_name="SimpleLLMAgent", task=user_message)
    run_id = ac.start()
    print(f"\n[AgentCrash] Run: {run_id}  →  http://localhost:8000")

    # AgentCrash: wrap tool functions. pause=True makes them breakpoint-able.
    traced_functions = {
        name: ac.traced(fn, tool=name, pause=True)
        for name, fn in available_functions.items()
    }

    messages = [
        {
            "role": "system",
            "content": """You are a helpful AI agent. You have access to tools.
Do not pretend that you used a tool. Actually use the available tools when necessary.
When a tool gives you information, use that information to continue solving the request.
Keep working until the user's request is complete.""",
        },
        {"role": "user", "content": user_message},
    ]

    try:
        while True:
            print("\n🤖 Agent is thinking...")

            response = client.chat.completions.create(
                model=MODEL, messages=messages, tools=tools, tool_choice="auto"
            )
            message = response.choices[0].message
            messages.append(message)

            # AgentCrash: record the LLM decision, including real token cost.
            usage = getattr(response, "usage", None)
            cost = price_usage(
                MODEL,
                prompt_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
                completion_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
            )
            tool_calls = getattr(message, "tool_calls", None) or []
            ac.event(
                "llm_call",
                {"model": MODEL, "messages": len(messages)},
                {
                    "content": _content(message) or "",
                    "tool_calls": [tc.function.name for tc in tool_calls],
                },
                cost_usd=cost,
                cost_source="measured",
            )

            if not tool_calls:
                answer = _content(message) or ""
                print("\n🤖 Agent:")
                print(answer)
                ac.finish("success")
                return answer

            for tool_call in tool_calls:
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                print(f"\n🔧 Tool selected: {function_name}")
                print(f"📦 Arguments: {arguments}")

                function = traced_functions.get(function_name)
                if function is None:
                    result = f"Unknown tool: {function_name}"
                else:
                    result = function(**arguments)  # recorded + breakpoint-able

                print(f"📤 Tool result: {result}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(result),
                    }
                )
    except Exception as exc:  # noqa: BLE001
        ac.finish("failed", error=str(exc))
        raise


if __name__ == "__main__":
    print("================================")
    print("      SIMPLE AI AGENT + AGENTCRASH")
    print("================================")
    print("Type 'exit' to quit.")
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() == "exit":
            break
        run_agent(user_input)
