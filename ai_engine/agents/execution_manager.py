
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


def classify_action(action):

    if not isinstance(action, str) or not action.strip():
        return None

    normalized = re.sub(
        r"\s+",
        " ",
        action.casefold()
    ).strip()

    # Recognized incident and ITSM targets.
    has_incident_target = bool(
        re.search(r"\bincidents?\b", normalized)
    )

    has_itsm_ticket_target = bool(
        re.search(r"\bitsm\s+tickets?\b", normalized)
    )

    has_itsm_system_target = bool(
        re.search(
            r"\bit\s+service\s+management\s+system\b",
            normalized
        )
    )

    has_itsm_target = (
        has_itsm_ticket_target or has_itsm_system_target
    )

    # Recognized action verbs.
    creation_verbs = (
        "create",
        "open",
        "raise",
        "log",
        "report",
        "initiate",
        "register",
        "submit",
        "generate"
    )

    has_creation_verb = any(
        re.search(rf"\b{verb}\b", normalized)
        for verb in creation_verbs
    )

    # Recognize noun-based phrases such as:
    # "incident creation process"
    # "incident creation"
    has_creation_phrase = bool(
        re.search(
            r"\b(?:incident|ticket)\s+creation\b",
            normalized
        )
    )

    has_incident_creation_process = bool(
        re.search(
            r"\bcreation\s+process\b",
            normalized
        )
    )

    if has_incident_target and (
        has_creation_verb
        or has_creation_phrase
        or has_incident_creation_process
    ):
        return "incident.create"

    if has_itsm_target and has_creation_verb:
        return "incident.create"

    return None


def validate_actions(plan):

    actions = plan.get("proposed_actions")

    if not isinstance(actions, list) or not actions:
        raise ValueError("The plan contains no proposed actions.")

    validated_actions = []

    for item in actions:

        if not isinstance(item, dict):
            raise ValueError("Invalid proposed action format.")

        if item.get("requires_approval") is not True:
            raise ValueError(
                "Every proposed action must require human approval."
            )

        action = item.get("action")

        action_type = classify_action(action)

        if action_type is None:
            raise ValueError(
                f"Unsupported action: {action}"
            )

        validated_actions.append({
            "action": action,
            "action_type": action_type
        })

    return validated_actions


def simulate_itsm_action(action):

    if action["action_type"] != "incident.create":
        raise ValueError("Unsupported ITSM action type.")

    return {
        "action": action["action"],
        "action_type": action["action_type"],
        "execution_mode": "MOCK",
        "result": "SIMULATED_SUCCESS",
        "message": (
            "Incident or ITSM ticket creation was simulated "
            "successfully. No real ITSM ticket was created."
        )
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
        "real_itsm_action_performed": False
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
