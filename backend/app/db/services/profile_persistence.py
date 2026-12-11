"""Atomic persistence for reviewed profile changes."""

from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from backend.app.agent.state import AgentState, StageEnum
from backend.app.db.repositories.case_repository import CaseRepository
from backend.app.db.repositories.confirmation_repository import ConfirmationRepository
from backend.app.db.repositories.evaluation_repository import SchemeEvaluationRepository
from backend.app.db.repositories.event_repository import EventRepository
from backend.app.db.repositories.profile_repository import ProfileConcurrencyError, ProfileRepository
from backend.app.profile.confirmation import ConfirmationManager
from backend.app.profile.schemas import ProfileConfirmation


def profile_version(db: Session, case_id: str) -> int:
    profile = ProfileRepository.get_by_case_id(db, case_id)
    return profile.version if profile else 0


def stage_profile_proposal(db: Session, state: AgentState) -> None:
    proposal = state.pending_confirmation
    if proposal:
        ConfirmationRepository.create_confirmation(
            db, proposal["confirmation_id"], state.case_id, proposal["changes"],
            proposal["raw_patch"], commit=False,
        )


def get_reviewed_proposal(
    db: Session, state: AgentState, expected_version: Optional[int],
) -> ProfileConfirmation:
    proposal = state.pending_confirmation or {}
    current = ConfirmationRepository.get_pending_by_case_id(db, state.case_id)
    if not current or current.id != proposal.get("confirmation_id"):
        raise ProfileConcurrencyError("This proposal is no longer pending. Refresh and review the current proposal.")
    if expected_version is not None and profile_version(db, state.case_id) != expected_version:
        raise ProfileConcurrencyError("The confirmed profile changed. Refresh and review the proposal again.")
    return ProfileConfirmation.model_validate(proposal)


def apply_reviewed_patch(
    db: Session, state: AgentState, confirmation: ProfileConfirmation,
    expected_version: Optional[int] = None,
) -> Tuple[Dict[str, Any], bool]:
    old_fingerprint = state.get_profile_fingerprint()
    updated_profile, _ = ConfirmationManager.apply_confirmation(confirmation, state)
    state.recompute_missing_information()
    fingerprint = state.get_profile_fingerprint()
    ProfileRepository.upsert_profile(
        db, state.case_id, updated_profile, fingerprint,
        expected_version=expected_version, commit=False,
    )
    invalidated = False
    if old_fingerprint != fingerprint:
        invalidated = bool(SchemeEvaluationRepository.mark_evaluations_stale(
            db, state.case_id, commit=False,
        ))
        state.invalidate_eligibility_if_stale()
    if state.stage == StageEnum.WAITING_FOR_PROFILE_CONFIRMATION.value:
        state.stage = (StageEnum.MISSING_INFO_COLLECTION if state.missing_information else StageEnum.ELIGIBILITY_READY).value
    CaseRepository.update_case(
        db, state.case_id, stage=state.stage,
        missing_information=state.missing_information, commit=False,
    )
    return updated_profile, invalidated


def confirm_and_persist_profile(
    db: Session, state: AgentState, expected_version: Optional[int] = None,
    *, commit: bool = True,
) -> Tuple[Dict[str, Any], bool]:
    try:
        CaseRepository.lock_case(db, state.case_id)
        confirmation = get_reviewed_proposal(db, state, expected_version)
        updated_profile, invalidated = apply_reviewed_patch(db, state, confirmation, expected_version)
        ConfirmationRepository.resolve_confirmation(db, confirmation.confirmation_id, "CONFIRMED", commit=False)
        EventRepository.record_agent_event(
            db=db, case_id=state.case_id, iteration=state.iteration, stage=state.stage,
            action="CONFIRM_PROFILE", reason_code="HUMAN_CONFIRMED",
            state_fingerprint=state.get_fingerprint(),
            event_data={"confirmed_fields": list(confirmation.raw_patch), "eligibility_invalidated": invalidated},
            commit=False,
        )
        if commit:
            db.commit()
        return updated_profile, invalidated
    except Exception:
        db.rollback()
        raise


def reject_and_persist_profile(
    db: Session, state: AgentState, expected_version: Optional[int] = None,
) -> Dict[str, Any]:
    try:
        CaseRepository.lock_case(db, state.case_id)
        confirmation = get_reviewed_proposal(db, state, expected_version)
        ConfirmationManager.reject_confirmation(confirmation, state)
        if state.stage == StageEnum.WAITING_FOR_PROFILE_CONFIRMATION.value:
            state.stage = (StageEnum.MISSING_INFO_COLLECTION if state.missing_information else StageEnum.ELIGIBILITY_READY).value
        ConfirmationRepository.resolve_confirmation(db, confirmation.confirmation_id, "REJECTED", commit=False)
        CaseRepository.update_case(db, state.case_id, stage=state.stage, commit=False)
        EventRepository.record_agent_event(
            db=db, case_id=state.case_id, iteration=state.iteration, stage=state.stage,
            action="REJECT_PROFILE", reason_code="HUMAN_REJECTED", state_fingerprint=state.get_fingerprint(),
            event_data={"rejected_fields": list(confirmation.raw_patch)}, commit=False,
        )
        db.commit()
        return state.profile
    except Exception:
        db.rollback()
        raise
