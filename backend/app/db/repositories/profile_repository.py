"""
Yojana Saathi - Profile Repository
==================================
Data access layer for confirmed citizen profiles with optimistic concurrency protection.
"""

from typing import Any, Dict, Optional
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from backend.app.db.models.profile import Profile


class ProfileConcurrencyError(Exception):
    """Raised when an update conflicts with a newer profile version in the database."""
    pass


class ProfileRepository:
    """Manages persistence of authoritative confirmed citizen profiles."""

    @staticmethod
    def get_by_case_id(db: Session, case_id: str) -> Optional[Profile]:
        return db.query(Profile).filter(Profile.case_id == case_id).first()

    @staticmethod
    def upsert_profile(
        db: Session,
        case_id: str,
        profile_data: Dict[str, Any],
        fingerprint: str,
        confirmed: bool = True,
        expected_version: Optional[int] = None,
        *, commit: bool = True,
    ) -> Profile:
        existing = ProfileRepository.get_by_case_id(db, case_id)
        current_version = existing.version if existing else 0
        if expected_version is not None and current_version != expected_version:
            raise ProfileConcurrencyError("The confirmed profile changed. Refresh and review the proposal again.")

        values = {
            "profile_data": profile_data, "profile_fingerprint": fingerprint,
            "confirmed": confirmed, "version": current_version + 1,
        }
        if existing:
            statement = update(Profile).where(
                Profile.case_id == case_id, Profile.version == current_version,
            ).values(**values)
        else:
            statement = insert(Profile).values(case_id=case_id, **values).on_conflict_do_nothing(
                index_elements=[Profile.case_id],
            )
        profile = db.scalars(
            statement.returning(Profile), execution_options={"populate_existing": True},
        ).one_or_none()
        if profile is None:
            raise ProfileConcurrencyError("The confirmed profile changed. Refresh and review the proposal again.")
        if commit:
            db.commit()
        return profile
