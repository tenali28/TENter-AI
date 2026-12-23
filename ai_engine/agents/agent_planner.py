import argparse
import json
import urllib.error
import urllib.request
import uuid

from datetime import datetime, timezone
from pathlib import Path

from backend.core.config import settings


DEFAULT_MODEL = settings.CLOUDFLARE_AI_MODEL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PENDING_APPROVAL_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "pending_approval"
)

CLOUDFLARE_API_URL = (
    "https://api.cloudflare.com/client/v4/accounts/"
    "{account_id}/ai/run/{model}"
)


def build_prompt(request):

    return f"""
Analyze the user's ITSM request and produce a proposed action plan.

Rules:
1. Identify the actual intent, such as incident creation,
   incident investigation, incident update, or information retrieval.
2. Do not claim that an action has been executed.
3. Never invent incident IDs, employee details, or system information.
4. If essential information is missing, list it.
5. Every proposed action must require human approval.
6. Return a JSON object following the requested structure.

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


def call_cloudflare(prompt, model, timeout=120):

    account_id = settings.CLOUDFLARE_ACCOUNT_ID
    api_token = settings.CLOUDFLARE_API_TOKEN

    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare Workers AI is not configured. "
            "Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN "
            "in your environment."
        )

    api_url = CLOUDFLARE_API_URL.format(
        account_id=account_id,
        model=model
    )

    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are TENter AI, an enterprise ITSM assistant. "
                    "Return only a valid JSON object. "
                    "Never claim that proposed actions were executed."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "response_format": {
            "type": "json_object"
        },
        "temperature": 0.1,
        "max_tokens": 2048
    }

    data = json.dumps(payload).encode("utf-8")

    http_request = urllib.request.Request(
        api_url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            http_request,
            timeout=timeout
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode(
            "utf-8",
            errors="replace"
        )

        raise RuntimeError(
            f"Cloudflare Workers AI request failed "
            f"(HTTP {error.code}): {error_body[:1000]}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Could not connect to Cloudflare Workers AI: "
            f"{error.reason}"
        ) from error

    except (TimeoutError, OSError) as error:
        raise RuntimeError(
            f"Cloudflare Workers AI connection failed: {error}"
        ) from error

    if not result.get("success", False):
        errors = result.get("errors", [])

        raise RuntimeError(
            "Cloudflare Workers AI returned an error: "
            + json.dumps(errors, ensure_ascii=False)
        )

    response_data = result.get("result", {}).get("response")

    if isinstance(response_data, dict):
        return response_data

    if isinstance(response_data, str):
        try:
            return json.loads(response_data)
        except json.JSONDecodeError as error:
            raise RuntimeError(
                "Cloudflare returned invalid JSON: "
                f"{error}"
            ) from error

    raise RuntimeError(
        "Cloudflare response did not contain a valid response object."
    )


def generate_plan(request, model=DEFAULT_MODEL):

    try:
        plan = call_cloudflare(
            prompt=build_prompt(request),
            model=model
        )

        if not isinstance(plan, dict):
            raise ValueError(
                "The generated plan must be a JSON object."
            )

        required_fields = [
            "request_summary",
            "intent",
            "proposed_actions",
            "missing_information"
        ]

        for field in required_fields:
            if field not in plan:
                raise ValueError(
                    f"Missing required field: {field}"
                )

        if not isinstance(plan["proposed_actions"], list):
            raise ValueError(
                "proposed_actions must be a list."
            )

        if not isinstance(plan["missing_information"], list):
            raise ValueError(
                "missing_information must be a list."
            )

        for action in plan["proposed_actions"]:
            if not isinstance(action, dict):
                raise ValueError(
                    "Each proposed action must be an object."
                )

            if not action.get("action") or not action.get("reason"):
                raise ValueError(
                    "Each action needs an action and reason."
                )

            action["requires_approval"] = True

        plan["plan_id"] = str(uuid.uuid4())
        plan["created_at"] = datetime.now(timezone.utc).isoformat()
        plan["requires_human_approval"] = True
        plan["status"] = "PENDING_APPROVAL"

        return plan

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
        json.dump(
            plan,
            file,
            indent=4,
            ensure_ascii=False
        )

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

    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="Cloudflare Workers AI model"
    )

    args = parser.parse_args()

    try:
        plan = generate_plan(
            args.request,
            model=args.model
        )

        file_path = save_plan(plan)

        print("\n========== TENTER AI ACTION PLAN ==========")
        print(
            json.dumps(
                plan,
                indent=4,
                ensure_ascii=False
            )
        )

        print("\n========== PLAN STORAGE ==========")
        print(f"Status: {plan['status']}")
        print(f"Saved to: {file_path}")

    except RuntimeError as error:
        print(f"\nERROR: {error}")


if __name__ == "__main__":
    main()
