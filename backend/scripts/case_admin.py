"""Trusted maintenance commands for installations that manage their own database."""

import argparse

from backend.app.case_access import key_digest, new_case_key
from backend.app.db.repositories.application_repository import ApplicationRepository
from backend.app.db.repositories.case_repository import CaseRepository
from backend.app.db.repositories.event_repository import EventRepository
from backend.app.db.session import SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    access = commands.add_parser("issue-owner-key", help="Issue a replacement key for a verified case owner")
    access.add_argument("case_id")
    approval = commands.add_parser("record-approval", help="Record approval after inspecting official evidence")
    approval.add_argument("case_id")
    approval.add_argument("application_id")
    approval.add_argument("--source", required=True, choices=["PORTAL", "OFFICIAL_NOTICE"])
    approval.add_argument("--reference", required=True, help="Official notification or application reference")
    approval.add_argument("--reviewed-by", required=True, help="Identifier of the reviewer who inspected the evidence")
    args = parser.parse_args()

    with SessionLocal.begin() as db:
        if not CaseRepository.lock_case(db, args.case_id):
            parser.error("Case not found.")
        if args.command == "issue-owner-key":
            key = new_case_key()
            case = CaseRepository.get_case(db, args.case_id)
            case.owner_access_digest = key_digest(key)
            case.operator_access_digest = None
        else:
            application = ApplicationRepository.get_application(db, args.application_id)
            if not application or application.case_id != args.case_id:
                parser.error("Application not found in this case.")
            if application.status not in {"SUBMITTED", "PENDING"}:
                parser.error("Only a submitted application can be recorded as approved.")
            if not args.reference.strip() or not args.reviewed_by.strip():
                parser.error("An official reference and reviewer are required.")
            application.status = "APPROVED"
            EventRepository.record_application_event(
                db, application.id, "OFFICIAL_APPROVAL_RECORDED",
                {"source": args.source, "reference": args.reference.strip(), "reviewed_by": args.reviewed_by.strip()},
                commit=False,
            )
    print(key if args.command == "issue-owner-key" else "Official approval recorded.")


if __name__ == "__main__":
    main()
