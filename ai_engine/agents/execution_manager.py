
import argparse
import json
import re

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

APPROVED_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "approved"
)

EXECUTION_RESULTS_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "execution_results"
)


# Only these explicitly declared action types are supported.
SUPPORTED_ACTION_TYPES = {
    "incident.create",
    "logs.collection",
    "employee.information_gathering",
    "configuration.analysis",
}


SIMULATION_MESSAGES = {
    "incident.create": (
        "Incident creation was simulated successfully. "
        "No real incident or ITSM ticket was created."
    ),
    "logs.collection": (
        "Log collection was simulated successfully. "
        "No real logs or system data were accessed or collected."
    ),
    "employee.information_gathering": (
        "Employee information gathering was simulated successfully. "
        "No employees were contacted or interviewed."
    ),
    "configuration.analysis": (
        "Configuration analysis was simulated successfully. "
        "No live system configuration was accessed or analyzed."
    ),
}


def validate_plan_id(plan_id):

    pattern = (
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
    )

    if not isinstance(plan_id, str) or not re.fullmatch(
        pattern, plan_id
    ):
        raise ValueError("Invalid plan ID format.")


def load_approved_plan(plan_id):

    validate_plan_id(plan_id)

    plan_path = APPROVED_DIR / f"{plan_id}.json"

    if not plan_path.is_file():
        raise FileNotFoundError(
            f"No approved plan found with ID: {plan_id}"
        )

    with plan_path.open("r", encoding="utf-8") as file:
        plan = json.load(file)

    if not isinstance(plan, dict):
        raise ValueError("Invalid plan format.")

    if plan.get("plan_id") != plan_id:
        raise ValueError("Plan ID does not match the requested ID.")

    if plan.get("status") != "APPROVED":
        raise ValueError("Only approved plans can be processed.")

    return plan


def validate_actions(plan):

    if not isinstance(plan, dict):
        raise ValueError("Invalid plan format.")

    actions = plan.get("proposed_actions")

    if not isinstance(actions, list) or not actions:
        raise ValueError("The plan contains no proposed actions.")

    validated_actions = []

    for index, item in enumerate(actions, start=1):

        if not isinstance(item, dict):
            raise ValueError(
                f"Invalid proposed action format at position {index}."
            )

        if item.get("requires_approval") is not True:
            raise ValueError(
                "Every proposed action must require human approval."
            )

        action = item.get("action")
        reason = item.get("reason")
        action_type = item.get("action_type")

        if not isinstance(action, str) or not action.strip():
            raise ValueError(
                f"Action description is missing at position {index}."
            )

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(
                f"Action reason is missing at position {index}."
            )

        # Do not guess action types from natural-language descriptions.
        if not isinstance(action_type, str):
            raise ValueError(
                f"Explicit action_type is required for action: {action}"
            )

        if action_type not in SUPPORTED_ACTION_TYPES:
            raise ValueError(
                f"Unsupported action type '{action_type}' "
                f"for action: {action}"
            )

        validated_actions.append({
            "action": action,
            "reason": reason,
            "action_type": action_type,
        })

    return validated_actions


def simulate_itsm_action(action):

    if not isinstance(action, dict):
        raise ValueError("Invalid action format.")

    action_type = action.get("action_type")

    if action_type not in SUPPORTED_ACTION_TYPES:
        raise ValueError(
            f"Unsupported action type: {action_type}"
        )

    description = action.get("action")

    if not isinstance(description, str) or not description.strip():
        raise ValueError("Action description is required.")

    return {
        "action": description,
        "action_type": action_type,
        "execution_mode": "MOCK",
        "result": "SIMULATED_SUCCESS",
        "message": SIMULATION_MESSAGES[action_type],
        "real_action_performed": False,
    }


def save_execution_result(result):

    EXECUTION_RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    result_path = (
        EXECUTION_RESULTS_DIR / f"{result['plan_id']}.json"
    )

    if result_path.exists():
        raise ValueError(
            "This plan has already been processed. "
            "Duplicate execution is not allowed."
        )

    temporary_path = result_path.with_suffix(".tmp")

    try:
        with temporary_path.open("x", encoding="utf-8") as file:
            json.dump(
                result,
                file,
                indent=4,
                ensure_ascii=False
            )

        temporary_path.replace(result_path)

    finally:
        if temporary_path.exists():
            temporary_path.unlink()

    return result_path


def execute_plan(plan_id):

    plan = load_approved_plan(plan_id)

    actions = validate_actions(plan)

    results = [
        simulate_itsm_action(action)
        for action in actions
    ]

    execution_result = {
        "plan_id": plan_id,
        "request_summary": plan["request_summary"],
        "original_status": plan["status"],
        "execution_status": "SIMULATED",
        "execution_mode": "MOCK",
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "reviewed_by": plan.get("reviewed_by"),
        "action_results": results,
        "real_itsm_action_performed": False,
    }

    result_path = save_execution_result(execution_result)

    return execution_result, result_path


def main():

    parser = argparse.ArgumentParser(
        description="TENter AI - Controlled Execution Manager"
    )

    parser.add_argument(
        "--id",
        required=True,
        help="ID of an approved action plan"
    )

    args = parser.parse_args()

    try:
        result, result_path = execute_plan(args.id)

        print("\n========== EXECUTION RESULT ==========")
        print(json.dumps(result, indent=4, ensure_ascii=False))

        print("\n========== EXECUTION STORAGE ==========")
        print(f"Saved to: {result_path}")

        print("\nNo real ITSM action was performed.")

    except (
        ValueError,
        FileNotFoundError,
        json.JSONDecodeError,
        OSError
    ) as error:
        print(f"\nEXECUTION BLOCKED: {error}")


if __name__ == "__main__":
    main()
