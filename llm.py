"""
Shared Ollama tool-calling loop for all OpenClaw agents.
No API keys — runs entirely on local models via Ollama.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

import ollama


def _to_tool_call_msg(tc) -> dict:
    """Convert an Ollama ToolCall object to a plain dict for the message list."""
    return {
        "name": tc.function.name,
        "arguments": tc.function.arguments,  # already a dict
    }


def extract_json(text: str) -> dict | list | None:
    """Pull the first JSON object/array from arbitrary text (fallback parser)."""
    # Prefer fenced code blocks
    m = re.search(r"```(?:json)?\s*([\[{].*?)\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    # Raw brace scan
    for start_ch, end_ch in (("{", "}"), ("[", "]")):
        s = text.find(start_ch)
        if s == -1:
            continue
        depth, end = 0, -1
        for i, ch in enumerate(text[s:], s):
            if ch == start_ch:
                depth += 1
            elif ch == end_ch:
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end > s:
            try:
                return json.loads(text[s:end])
            except Exception:
                pass
    return None


def chat_with_tools(
    model: str,
    system: str,
    user: str,
    tools: list[dict],
    tool_map: dict[str, Callable],
    max_steps: int = 25,
    label: str = "agent",
    result_key: str | None = None,
) -> tuple[str, dict]:
    """
    Run an Ollama tool-calling loop.

    Returns (final_text, accumulated_data).
    accumulated_data is populated by tool calls that return structured dicts.
    If the model never calls a tool and result_key is set, attempts to JSON-parse
    the final text response as a fallback.
    """
    messages: list[dict] = [
        {"role": "system", "content": system},
        {"role": "user",   "content": user},
    ]
    accumulated: dict = {}
    final_text = ""

    for step in range(max_steps):
        resp = ollama.chat(
            model=model,
            messages=messages,
            tools=tools,
            options={"temperature": 0.1},
        )
        msg = resp.message
        final_text = msg.content or ""

        if not msg.tool_calls:
            # No tool call — try to extract JSON from text as fallback
            if result_key:
                parsed = extract_json(final_text)
                if parsed:
                    if isinstance(parsed, dict):
                        accumulated.update(parsed)
                    else:
                        accumulated[result_key] = parsed
            break

        # Append assistant turn with tool calls
        messages.append({
            "role": "assistant",
            "content": final_text,
            "tool_calls": [
                {"function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls
            ],
        })

        # Execute each tool call and append result
        for tc in msg.tool_calls:
            fn_name = tc.function.name
            fn_args = tc.function.arguments  # dict
            print(f"  [{label}] ⚙ {fn_name}({', '.join(str(k) for k in fn_args)})")
            try:
                out = tool_map[fn_name](**fn_args)
            except KeyError:
                out = {"error": f"Unknown tool: {fn_name}"}
            except Exception as exc:
                out = {"error": str(exc)}

            # Accumulate structured results
            if isinstance(out, dict):
                for k, v in out.items():
                    accumulated.setdefault(k, v)

            messages.append({
                "role": "tool",
                "content": json.dumps(out, default=str)[:5000],
            })

    return final_text, accumulated
