
import argparse

from sqlalchemy import select

from backend.authentication.roles import UserRole
from backend.database.models.user import User
from backend.database.session import SessionLocal


def main():
    parser = argparse.ArgumentParser(
        description="Promote an existing TENter AI user to ADMIN."
    )

    parser.add_argument(
        "email",
        help="Email address of the existing user."
    )

    args = parser.parse_args()
    email = args.email.strip().lower()

    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        if user is None:
            print("User not found. Register the account first.")
            return

        if user.role == UserRole.ADMIN:
            print("This user is already an ADMIN.")
            return

        print(f"Selected account: {user.email}")
        print(f"Current role: {user.role.value}")

        confirmation = input(
            "Type YES to promote this user to ADMIN: "
        )

        if confirmation != "YES":
            print("Operation cancelled.")
            return

        user.role = UserRole.ADMIN
        db.commit()

        print("User successfully promoted to ADMIN.")


if __name__ == "__main__":
    main()
