
import argparse
import json

from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PENDING_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "pending_approval"
)

APPROVED_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "approved"
)

REJECTED_DIR = (
    PROJECT_ROOT / "artifacts" / "agent_workflow" / "rejected"
)


def load_plan(plan_id):

    if Path(plan_id).name != plan_id:
        raise ValueError("Invalid plan ID.")

    file_path = PENDING_DIR / f"{plan_id}.json"

    if not file_path.is_file():
        raise FileNotFoundError(
            f"No pending plan found with ID: {plan_id}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_plan(plan, destination):

    destination.mkdir(parents=True, exist_ok=True)

    file_path = destination / f"{plan['plan_id']}.json"

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(plan, file, indent=4, ensure_ascii=False)

    return file_path


def list_pending_plans():

    PENDING_DIR.mkdir(parents=True, exist_ok=True)

    files = list(PENDING_DIR.glob("*.json"))

    if not files:
        print("No pending plans.")
        return

    print("\n========== PENDING APPROVAL PLANS ==========")

    for file_path in files:
        with file_path.open("r", encoding="utf-8") as file:
            plan = json.load(file)

        print(f"\nPlan ID: {plan['plan_id']}")
        print(f"Request: {plan['request_summary']}")
        print(f"Intent: {plan['intent']}")
        print(f"Status: {plan['status']}")


def decide_plan(plan_id, decision, reviewer):

    if not reviewer.strip():
        raise ValueError("Reviewer identity is required.")

    plan = load_plan(plan_id)

    if plan.get("status") != "PENDING_APPROVAL":
        raise ValueError("Plan is not awaiting approval.")

    plan["reviewed_by"] = reviewer
    plan["reviewed_at"] = datetime.now(timezone.utc).isoformat()

    if decision == "approve":
        plan["status"] = "APPROVED"
        destination = APPROVED_DIR

    elif decision == "reject":
        plan["status"] = "REJECTED"
        destination = REJECTED_DIR

    else:
        raise ValueError("Decision must be approve or reject.")

    saved_path = save_plan(plan, destination)

    PENDING_DIR.joinpath(f"{plan_id}.json").unlink()

    return plan, saved_path


def main():

    parser = argparse.ArgumentParser(
        description="TENter AI - Human Approval Manager"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    subparsers.add_parser(
        "list",
        help="List pending approval plans"
    )

    approve_parser = subparsers.add_parser(
        "approve",
        help="Approve a proposed action plan"
    )

    approve_parser.add_argument("--id", required=True)
    approve_parser.add_argument("--reviewer", required=True)

    reject_parser = subparsers.add_parser(
        "reject",
        help="Reject a proposed action plan"
    )

    reject_parser.add_argument("--id", required=True)
    reject_parser.add_argument("--reviewer", required=True)

    args = parser.parse_args()

    try:
        if args.command == "list":
            list_pending_plans()
            return

        decision = args.command

        plan, saved_path = decide_plan(
            args.id,
            decision,
            args.reviewer
        )

        print("\n========== HUMAN REVIEW RESULT ==========")
        print(f"Plan ID: {plan['plan_id']}")
        print(f"Decision: {plan['status']}")
        print(f"Reviewed by: {plan['reviewed_by']}")
        print(f"Saved to: {saved_path}")

        print("\nNo ITSM action has been executed.")

    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        print(f"\nERROR: {error}")


if __name__ == "__main__":
    main()
