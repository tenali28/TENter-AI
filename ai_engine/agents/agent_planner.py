
import argparse
import json
import urllib.error
import urllib.request
import uuid

from datetime import datetime, timezone
from pathlib import Path


DEFAULT_MODEL = "qwen2.5:3b"
OLLAMA_URL = "http://localhost:11434/api/generate"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PENDING_APPROVAL_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "pending_approval"
)


def build_prompt(request):

    return f"""
You are TENter AI, an enterprise ITSM assistant.

Analyze the user's ITSM request and produce a proposed action plan.

Rules:
1. Identify the actual intent, such as incident creation,
   incident investigation, incident update, or information retrieval.
2. Do not claim that an action has been executed.
3. Never invent incident IDs, employee details, or system information.
4. If essential information is missing, list it.
5. Every proposed action must require human approval.
6. Return valid JSON only.

Expected JSON structure:
{{
    "request_summary": "Short summary",
    "intent": "Identified intent",
    "proposed_actions": [
        {{
            "action": "Proposed action",
            "reason": "Why this action is proposed",
            "requires_approval": true
        }}
    ],
    "missing_information": [],
    "requires_human_approval": true,
    "status": "PENDING_APPROVAL"
}}

User request:
{request}
"""


def generate_plan(request, model=DEFAULT_MODEL):

    payload = {
        "model": model,
        "prompt": build_prompt(request),
        "stream": False,
        "format": "json"
    }

    data = json.dumps(payload).encode("utf-8")

    http_request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(http_request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        plan = json.loads(result["response"])

        if not isinstance(plan, dict):
            raise ValueError("The generated plan must be a JSON object.")

        required_fields = [
            "request_summary",
            "intent",
            "proposed_actions",
            "missing_information"
        ]

        for field in required_fields:
            if field not in plan:
                raise ValueError(f"Missing required field: {field}")

        if not isinstance(plan["proposed_actions"], list):
            raise ValueError("proposed_actions must be a list.")

        if not isinstance(plan["missing_information"], list):
            raise ValueError("missing_information must be a list.")

        for action in plan["proposed_actions"]:
            if not isinstance(action, dict):
                raise ValueError("Each proposed action must be an object.")

            if not action.get("action") or not action.get("reason"):
                raise ValueError("Each action needs an action and reason.")

            action["requires_approval"] = True

        plan["plan_id"] = str(uuid.uuid4())
        plan["created_at"] = datetime.now(timezone.utc).isoformat()
        plan["requires_human_approval"] = True
        plan["status"] = "PENDING_APPROVAL"

        return plan

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Could not connect to Ollama. Make sure Ollama is running."
        ) from error

    except (KeyError, json.JSONDecodeError, ValueError) as error:
        raise RuntimeError(
            f"Could not generate a valid action plan: {error}"
        ) from error


def save_plan(plan):

    PENDING_APPROVAL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = PENDING_APPROVAL_DIR / f"{plan['plan_id']}.json"

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(plan, file, indent=4, ensure_ascii=False)

    return file_path


def main():

    parser = argparse.ArgumentParser(
        description="TENter AI - ITSM Agent Planner"
    )

    parser.add_argument(
        "--request",
        required=True,
        help="Natural-language ITSM request"
    )

    args = parser.parse_args()

    try:
        plan = generate_plan(args.request)
        file_path = save_plan(plan)

        print("\n========== TENTER AI ACTION PLAN ==========")
        print(json.dumps(plan, indent=4, ensure_ascii=False))

        print("\n========== PLAN STORAGE ==========")
        print(f"Status: {plan['status']}")
        print(f"Saved to: {file_path}")

    except RuntimeError as error:
        print(f"\nERROR: {error}")


if __name__ == "__main__":
    main()
