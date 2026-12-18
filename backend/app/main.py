"""
Yojana Saathi - FastAPI Application Entry Point
================================================
Exposes REST endpoints for case lifecycle, natural language intake, human confirmation,
and database-backed state synchronization.
"""

from contextlib import asynccontextmanager
import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, FastAPI, Request, Response, HTTPException, status, File, UploadFile, Form
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from pathlib import Path
from fastapi.staticfiles import StaticFiles

from backend.app.case_access import (
    CaseRole, check_case_key, key_digest, new_case_key, require_application,
    require_case_access, require_document, set_case_cookie,
)
from backend.app.agent.actions import ActionType
from backend.app.agent.controller import AgentController
from backend.app.agent.dispatcher import ActionDispatcher
from backend.app.agent.state import AgentState
from backend.app.agent.provider import DeterministicActionProvider
from backend.app.profile.intake import STANDARD_QUESTIONS, field_label, prepare_questions, question_payload
from backend.app.profile.normalizer import CHOICES, BOOLEAN_FIELDS
from backend.app.services.voice_service import LOCALIZED_QUESTIONS
from backend.app.db.repositories.application_repository import ApplicationRepository
from backend.app.db.repositories.case_repository import CaseRepository
from backend.app.db.repositories.evaluation_repository import SchemeEvaluationRepository
from backend.app.db.repositories.event_repository import EventRepository
from backend.app.db.repositories.profile_repository import (
    ProfileConcurrencyError,
    ProfileRepository,
)
from backend.app.db.services.profile_persistence import (
    confirm_and_persist_profile,
    reject_and_persist_profile,
    profile_version,
    stage_profile_proposal,
)
from backend.app.db.services.state_persistence import load_case, persist_agent_state
from backend.app.db.session import check_db_connection, engine, get_db
from backend.app.profile.coordinator import ProfileCoordinator
from backend.app.schemas.profile import CitizenProfile
from backend.app.schemas.multi_scheme import (
    ApplicationItemResponse,
    ApplicationListResponse,
    SchemeEvaluationListResponse,
    SchemeOutcomeItem,
    SelectSchemesRequest,
    UpdateApplicationStatusRequest,
)
from backend.app.services.multi_scheme_coordinator import MultiSchemeCoordinator
from backend.app.services.scheme_loader import load_all_schemes
from backend.app.schemas.handoff import HandoffPackageResponse, PreSubmissionVerification
from backend.app.services.handoff_service import HandoffService, PreSubmissionBlockedError
from backend.app.schemas.rejection import RejectionEvidenceRequest, RejectionDecodeResult, RecoveryActionRequest, RecoveryStateResponse
from backend.app.services.rejection_recovery_service import RejectionRecoveryService
from backend.app.schemas.voice import (
    LANGUAGE_METADATA,
    SUPPORTED_LANGUAGES,
    SupportedLanguagesResponse,
    VoiceTurnResponse,
)
from backend.app.services.voice_service import VoiceService
from backend.app.services.voice_ui import VOICE_UI_HTML

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager."""
    # Startup: verify database connection
    db_ok = check_db_connection()
    if db_ok:
        logger.info("Connected to the case store.")
    else:
        logger.warning("Database connection failed during startup.")
    yield
    # Shutdown: clean up connection pool
    engine.dispose()
    logger.info("Case store connections closed.")


app = FastAPI(
    title="Yojana Saathi API",
    description="Welfare Intelligence & Scheme Eligibility Orchestration Engine",
    version="1.0.0",
    lifespan=lifespan,
)

case_router = APIRouter(prefix="/api/cases/{case_id}", dependencies=[Depends(require_case_access)])
application_router = APIRouter(
    prefix="/applications/{application_id}", dependencies=[Depends(require_application)],
)

profile_coordinator = ProfileCoordinator()
agent_controller = AgentController(provider=DeterministicActionProvider())
handoff_service = HandoffService()
rejection_recovery_service = RejectionRecoveryService()
voice_service = VoiceService(
    profile_coordinator=profile_coordinator,
    agent_controller=agent_controller,
)

# Mount static directory for frontend assets
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/", response_class=HTMLResponse, tags=["Web UI"])
def web_ui_endpoint():
    """
    Renders the complete unified citizen + CSC/VLE web application shell.
    """
    template_path = Path(__file__).resolve().parent / "templates" / "index.html"
    if not template_path.exists():
        raise HTTPException(status_code=500, detail="Web UI template missing.")
    with open(template_path, "r", encoding="utf-8") as f:
        html_content = f.read()
    if engine.name == "sqlite":
        html_content = html_content.replace("<body>", '<body><div class="preview-note">Temporary preview · Use sample details. Cases expire when the server stops.</div>')
    return HTMLResponse(content=html_content)


# =========================================================================
# HEALTH ENDPOINTS
# =========================================================================

@app.get("/health", tags=["Health"])
@app.get("/health/db", tags=["Health"])
def health_check():
    """
    Performs real database ping query (SELECT 1).
    Never exposes database passwords, hosts, or connection URLs.
    """
    db_ok = check_db_connection()
    if not db_ok:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "database": "unreachable"},
        )
    return {"status": "ok", "database": "ok"}


# =========================================================================
# SCHEMAS FOR API REQUESTS / RESPONSES
# =========================================================================

class CreateCaseRequest(BaseModel):
    goal: Optional[str] = "Identify applicable welfare schemes and orchestrate readiness"
    candidate_schemes: Optional[List[str]] = Field(default_factory=list)


class CaseResponse(BaseModel):
    case_id: str
    access_role: CaseRole = "owner"
    status: str
    goal: str
    stage: str
    iteration: int
    missing_information: List[str]
    candidate_schemes: List[str]
    eligible_schemes: List[str]
    eliminated_schemes: List[str]
    has_pending_confirmation: bool
    active_application_id: Optional[str] = None


class CreatedCaseResponse(CaseResponse):
    access_key: str


class CaseSessionRequest(BaseModel):
    access_key: str = Field(min_length=1, max_length=128)


class UserMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1800)
    answer_field: Optional[str] = None
    review_id: Optional[str] = None


class MessageResponse(BaseModel):
    case_id: str
    status: str
    message: str
    confirmation_required: bool
    confirmation_id: Optional[str] = None
    profile_version: int = 0
    changes: List[Dict[str, Any]] = Field(default_factory=list)
    ambiguous_fields: List[str] = Field(default_factory=list)
    clarification_options: List[str] = Field(default_factory=list)
    stage: str


class ProfileResponse(BaseModel):
    case_id: str
    confirmed_profile: Dict[str, Any]
    fingerprint: Optional[str] = None
    version: Optional[int] = None
    pending_confirmation: Optional[Dict[str, Any]] = None


class ConfirmProfileRequest(BaseModel):
    confirmation_id: str
    expected_version: int = Field(ge=0)
    scheme_id: Optional[str] = None
    skipped: List[str] = Field(default_factory=list)


# =========================================================================
# CASE MANAGEMENT ENDPOINTS
# =========================================================================

@app.post("/api/cases", response_model=CreatedCaseResponse, status_code=status.HTTP_201_CREATED, tags=["Cases"])
def create_case_endpoint(
    payload: CreateCaseRequest, request: Request, response: Response, db: Session = Depends(get_db),
):
    """Creates a new assistance case and persists it to PostgreSQL."""
    candidate_schemes = payload.candidate_schemes or []
    key = new_case_key()
    case = CaseRepository.create_case(
        db=db,
        owner_access_digest=key_digest(key),
        goal=payload.goal,
        candidate_schemes=candidate_schemes,
    )
    set_case_cookie(request, response, case.id, key)
    return CreatedCaseResponse(
        access_key=key,
        case_id=case.id,
        status=case.status,
        goal=case.goal,
        stage=case.stage,
        iteration=case.iteration,
        missing_information=case.missing_information,
        candidate_schemes=case.candidate_schemes,
        eligible_schemes=[],
        eliminated_schemes=[],
        has_pending_confirmation=False,
    )


@app.post("/api/cases/{case_id}/access/session", tags=["Cases"])
def open_case_session(
    case_id: str, payload: CaseSessionRequest, request: Request, response: Response,
    db: Session = Depends(get_db),
):
    role = check_case_key(db, case_id, payload.access_key)
    set_case_cookie(request, response, case_id, payload.access_key)
    return {"role": role}


@case_router.post("/access/operator", tags=["Cases"])
def rotate_operator_access(
    case_id: str, response: Response, role: CaseRole = Depends(require_case_access),
    db: Session = Depends(get_db),
):
    if role != "owner":
        raise HTTPException(status_code=403, detail="Only the case owner can grant operator access.")
    case = CaseRepository.get_case(db, case_id)
    key = new_case_key()
    case.operator_access_digest = key_digest(key)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"access_key": key}


@case_router.delete("/access/operator", status_code=204, tags=["Cases"])
def revoke_operator_access(
    case_id: str, role: CaseRole = Depends(require_case_access), db: Session = Depends(get_db),
):
    if role != "owner":
        raise HTTPException(status_code=403, detail="Only the case owner can revoke operator access.")
    case = CaseRepository.get_case(db, case_id)
    case.operator_access_digest = None
    db.commit()


@case_router.get("", response_model=CaseResponse, tags=["Cases"])
def get_case_endpoint(
    case_id: str, role: CaseRole = Depends(require_case_access), db: Session = Depends(get_db),
):
    """Retrieves full case status and current eligibility state from PostgreSQL."""
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    case_db = CaseRepository.get_case(db, case_id)
    prepare_questions(state)
    return CaseResponse(
        access_role=role,
        case_id=state.case_id,
        status=case_db.status if case_db else "ACTIVE",
        goal=state.goal,
        stage=state.stage,
        iteration=state.iteration,
        missing_information=state.missing_information,
        candidate_schemes=state.candidate_schemes,
        eligible_schemes=state.eligible_schemes,
        eliminated_schemes=state.eliminated_schemes,
        has_pending_confirmation=bool(state.pending_confirmation),
        active_application_id=state.active_application_id,
    )


@case_router.post("/messages", response_model=MessageResponse, tags=["Cases"])
def process_message_endpoint(
    case_id: str, payload: UserMessageRequest, db: Session = Depends(get_db)
):
    """
    Submits user text to the case:
    1. Extracts structured profile facts.
    2. Proposes patch and stages for human confirmation.
    3. Persists state updates to PostgreSQL.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    answer_field = payload.answer_field
    if not answer_field and not state.pending_confirmation and state.stage != "WAITING_FOR_USER_INPUT":
        answer_field = question_payload(state).get("field")
    try:
        coord_result = profile_coordinator.process_user_message(
            state, payload.message, allow_inline_decisions=False,
            answer_field=answer_field, review_id=payload.review_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    stage_profile_proposal(db, state)
    version = profile_version(db, case_id)
    persist_agent_state(db, state, persist_profile=False)

    return MessageResponse(
        case_id=case_id,
        status=coord_result.get("status", "SUCCESS"),
        message=coord_result.get("message", "Message processed."),
        confirmation_required=coord_result.get("confirmation_required", False),
        confirmation_id=(state.pending_confirmation or {}).get("confirmation_id"),
        profile_version=version,
        changes=coord_result.get("changes", []),
        ambiguous_fields=coord_result.get("ambiguous_fields", []),
        clarification_options=coord_result.get("clarification_options", []),
        stage=state.stage,
    )


@case_router.get("/agent/next-question", tags=["Cases"])
def get_next_agent_question_endpoint(
    case_id: str, db: Session = Depends(get_db), scheme_id: Optional[str] = None, skip: str = "",
):
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail="Case not found.")
    if scheme_id and scheme_id not in {s.scheme_id for s in load_all_schemes()}:
        raise HTTPException(status_code=404, detail="Scheme not found.")
    return question_payload(state, scheme_id, skip.split(","))


# =========================================================================
# PROFILE & CONFIRMATION ENDPOINTS
# =========================================================================

@case_router.get("/profile", response_model=ProfileResponse, tags=["Profile"])
def get_profile_endpoint(case_id: str, db: Session = Depends(get_db)):
    """Retrieves confirmed profile facts and any pending confirmation request."""
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    profile_db = ProfileRepository.get_by_case_id(db, case_id)
    return ProfileResponse(
        case_id=case_id,
        confirmed_profile=state.profile,
        fingerprint=profile_db.profile_fingerprint if profile_db else None,
        version=profile_db.version if profile_db else 0,
        pending_confirmation=state.pending_confirmation,
    )


# A profile review can advance intake or eligibility. Documents and lifecycle
# transitions still require their dedicated actions.
PROFILE_REVIEW_ACTIONS = {
    ActionType.ASK_QUESTION, ActionType.RUN_ELIGIBILITY, ActionType.EVALUATE_SCHEMES,
    ActionType.REEVALUATE_SCHEMES, ActionType.FINISH, ActionType.NO_SUPPORTED_MATCH,
    ActionType.ESCALATE_HUMAN,
}


def _confirm_profile_and_advance(
    db: Session, state: AgentState, version: int, scheme_id=None, skipped=(),
) -> Dict[str, Any]:
    profile, invalidated = confirm_and_persist_profile(db, state, version, commit=False)
    db.flush()
    agent_state = state.model_copy(deep=True)
    next_question = None
    agent_message = None
    agent_action = None
    try:
        with db.begin_nested():
            prepare_questions(agent_state, scheme_id, skipped)
            # A reviewed human answer starts a new bounded step, even on a long case.
            agent_state.max_iterations = max(agent_state.max_iterations, agent_state.iteration + 1)
            controller = AgentController(provider=agent_controller.provider, dispatcher=ActionDispatcher(db))
            # Each confirmation starts a fresh human turn. Keep the history, but do
            # not penalize unanswered questions as repetitions of an automated step.
            history = agent_state.asked_questions
            agent_state.asked_questions = []
            activity, result = controller.step(agent_state, allowed_actions=PROFILE_REVIEW_ACTIONS)
            agent_state.asked_questions = list(dict.fromkeys(history + agent_state.asked_questions))
            if activity.selected_action == ActionType.ASK_QUESTION.value:
                next_question = question_payload(agent_state, scheme_id, skipped, activity.selected_field)
            elif activity.selected_action in {
                ActionType.RUN_ELIGIBILITY.value, ActionType.EVALUATE_SCHEMES.value, ActionType.REEVALUATE_SCHEMES.value,
            }:
                agent_message = "Your scheme results are ready. You can add missing details for any scheme."
            else:
                agent_message = result.get("message")
            agent_action = activity.selected_action
            persist_agent_state(db, agent_state, activity, persist_profile=False, commit=False)
    except Exception:
        logger.exception("Could not advance agent after confirming case %s", state.case_id)
        agent_state = state
        next_question = None
        agent_action = None
        agent_message = "Your profile is confirmed. Try Scheme Discovery or continue in chat."
    db.commit()
    return {
        "status": "CONFIRMED", "confirmed_profile": profile, "confirmation_required": False,
        "missing_information": agent_state.missing_information, "stage": agent_state.stage,
        "eligibility_invalidated": invalidated, "agent_action": agent_action,
        "agent_message": agent_message, "agent_question": next_question,
    }


@case_router.post("/profile/confirm", tags=["Profile"])
def confirm_profile_endpoint(
    case_id: str, payload: ConfirmProfileRequest, db: Session = Depends(get_db)
):
    """
    Authoritatively confirms pending profile facts.
    Applies patch, updates PostgreSQL transactionally, and invalidates stale evaluations.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    if payload.scheme_id and payload.scheme_id not in {s.scheme_id for s in load_all_schemes()}:
        raise HTTPException(status_code=404, detail="Scheme not found.")
    if (state.pending_confirmation or {}).get("confirmation_id") != payload.confirmation_id:
        raise HTTPException(status_code=409, detail="This proposal is no longer pending. Refresh and review the current proposal.")
    try:
        return _confirm_profile_and_advance(db, state, payload.expected_version, payload.scheme_id, payload.skipped)
    except ProfileConcurrencyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@case_router.post("/profile/reject", tags=["Profile"])
def reject_profile_endpoint(
    case_id: str, payload: ConfirmProfileRequest, db: Session = Depends(get_db),
):
    """
    Rejects pending proposed facts.
    Confirmed profile in PostgreSQL remains completely untouched.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    if (state.pending_confirmation or {}).get("confirmation_id") != payload.confirmation_id:
        raise HTTPException(status_code=409, detail="This proposal is no longer pending. Refresh and review the current proposal.")
    try:
        rejected_profile = reject_and_persist_profile(db, state, payload.expected_version)
    except ProfileConcurrencyError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "status": "REJECTED",
        "confirmed_profile": rejected_profile,
        "message": "Proposed profile facts rejected. Confirmed profile unchanged.",
    }


class ManualEditProfileRequest(BaseModel):
    field: str
    value: Any
    auto_confirm: bool = False


@app.get("/api/profile/fields", tags=["Profile"])
def get_supported_profile_fields_endpoint():
    """Lists supported citizen profile fields with friendly questions and types."""
    fields_meta = []
    for f_name, f_info in CitizenProfile.model_fields.items():
        question = STANDARD_QUESTIONS.get(f_name, f"What is your {f_name.replace('_', ' ')}?")
        kind = "string"
        options = None
        if f_name in BOOLEAN_FIELDS:
            kind = "boolean"
            options = [
                {"label": "Yes (True)", "value": "true"},
                {"label": "No (False)", "value": "false"},
            ]
        elif "int" in str(f_info.annotation).lower() or "float" in str(f_info.annotation).lower():
            kind = "number"

        fields_meta.append({
            "name": f_name,
            "label": field_label(f_name),
            "translations": LOCALIZED_QUESTIONS.get(f_name, {}),
            "choices": CHOICES.get(f_name, {}),
            "question": question,
            "kind": kind,
            "options": options,
            "type": str(f_info.annotation),
            "description": question,
        })
    return {"fields": fields_meta}


@case_router.post("/profile/edit", tags=["Profile"])
def edit_profile_field_endpoint(
    case_id: str, payload: ManualEditProfileRequest, db: Session = Depends(get_db)
):
    """
    Directly updates a profile field manually:
    - Bypasses Gemini fact extraction.
    - Uses deterministic schema validation.
    - If auto_confirm=True, confirms immediately and invalidates stale evaluations.
    - Otherwise stages as pending confirmation.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    try:
        res = profile_coordinator.apply_manual_edit(
            state=state,
            field=payload.field,
            value=payload.value,
            auto_confirm=False,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    version = profile_version(db, case_id)
    if res.get("status") == "UNCHANGED" or not res.get("confirmation_id"):
        return {**res, "profile_version": version}
    stage_profile_proposal(db, state)
    if payload.auto_confirm and res.get("confirmation_required"):
        db.flush()
        return _confirm_profile_and_advance(db, state, version)
    persist_agent_state(db, state, persist_profile=False)
    return {**res, "profile_version": version}


# =========================================================================
# OBSERVABILITY ENDPOINTS
# =========================================================================

@case_router.get("/activity", tags=["Observability"])
def get_activity_endpoint(case_id: str, db: Session = Depends(get_db)):
    """Retrieves chronological Agent Activity audit log for the case."""
    events = EventRepository.list_agent_events(db, case_id)
    return {
        "case_id": case_id,
        "events": [
            {
                "id": ev.id,
                "iteration": ev.iteration,
                "stage": ev.stage,
                "action": ev.action,
                "reason_code": ev.reason_code,
                "selected_field": ev.selected_field,
                "state_fingerprint": ev.state_fingerprint,
                "event_data": ev.event_data,
                "created_at": ev.created_at.isoformat() if ev.created_at else None,
            }
            for ev in events
        ],
    }


# =========================================================================
# MULTI-SCHEME EVALUATION & SELECTION ENDPOINTS
# =========================================================================

@case_router.post(
    "/schemes/evaluate",
    response_model=SchemeEvaluationListResponse,
    tags=["Multi-Scheme"],
)
def evaluate_case_schemes_endpoint(case_id: str, db: Session = Depends(get_db)):
    """
    Evaluates all supported candidate schemes independently for the case.
    Persists evaluation outcomes with current profile fingerprint.
    Does not rank or recommend schemes.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    if state.pending_confirmation:
        raise HTTPException(
            status_code=400,
            detail="Please save or discard your answers before checking schemes.",
        )

    try:
        items = MultiSchemeCoordinator.evaluate_all_candidate_schemes(state, db=db)
        persist_agent_state(db, state, persist_profile=False)
        return SchemeEvaluationListResponse(
            case_id=case_id,
            profile_fingerprint=state.get_profile_fingerprint(),
            total_evaluated=len(items),
            schemes=items,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@case_router.get(
    "/schemes",
    response_model=SchemeEvaluationListResponse,
    tags=["Multi-Scheme"],
)
def get_case_schemes_endpoint(case_id: str, db: Session = Depends(get_db)):
    """
    Retrieves the latest evaluations for the case.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    evals = SchemeEvaluationRepository.list_active_for_case(db, case_id)
    all_catalog = {s.scheme_id: s for s in load_all_schemes()}

    outcome_items: List[SchemeOutcomeItem] = []
    for ev in evals:
        s_def = all_catalog.get(ev.scheme_id)
        s_name = s_def.title_en if s_def else ev.scheme_id
        is_selectable = ev.outcome in ["FULLY_ELIGIBLE", "ACTIONABLE_PREPARATION_REQUIRED"]
        existing_app_id = state.applications.get(ev.scheme_id, {}).get("id")

        outcome_items.append(
            SchemeOutcomeItem(
                scheme_id=ev.scheme_id,
                scheme_name=s_name,
                outcome=ev.outcome,
                eligible=is_selectable,
                selectable=is_selectable,
                missing_information=prepare_questions(state, ev.scheme_id) if s_def else [],
                failed_conditions=ev.reasons.get("failed_criteria", []) if isinstance(ev.reasons, dict) else [],
                unknown_conditions=ev.reasons.get("unresolved_criteria", []) if isinstance(ev.reasons, dict) else [],
                reasons=[ev.reasons.get("summary", "")] if isinstance(ev.reasons, dict) and ev.reasons.get("summary") else [],
                summary_reason=ev.reasons.get("summary", "") if isinstance(ev.reasons, dict) else "",
                profile_fingerprint=ev.profile_fingerprint,
                rules_version=ev.rules_version,
                evaluated_at=ev.evaluated_at.isoformat() if ev.evaluated_at else None,
                application_id=existing_app_id,
            )
        )

    return SchemeEvaluationListResponse(
        case_id=case_id,
        profile_fingerprint=state.get_profile_fingerprint(),
        total_evaluated=len(outcome_items),
        schemes=outcome_items,
    )


@app.get("/api/schemes/catalog", tags=["Multi-Scheme"])
def get_schemes_catalog_endpoint():
    """Returns the full curated catalog of all 13 supported welfare schemes in canonical order."""
    schemes = load_all_schemes()
    return {
        "total_schemes": len(schemes),
        "schemes": [
            {
                "scheme_id": s.scheme_id,
                "title_en": s.title_en,
                "title_hi": getattr(s, "title_hi", None) or s.title_en,
                "title_te": getattr(s, "title_te", None) or s.title_en,
                "department": getattr(s, "department", getattr(s, "ministry", "Government Welfare")),
                "ministry": getattr(s, "ministry", "Government of India"),
                "target_beneficiary": ", ".join(s.target_audience or []).replace("_", " "),
                "benefit_summary": (s.benefit or {}).get("summary_en", ""),
                "required_fields": [c.field for c in s.eligibility.conditions],
                "required_documents": [
                    {
                        "doc_id": d.doc_id,
                        "name_en": d.name_en,
                        "is_mandatory": getattr(d, "is_mandatory", True),
                    }
                    for d in getattr(s, "required_documents", [])
                ],
            }
            for s in schemes
        ],
    }


@case_router.post(
    "/schemes/select",
    response_model=ApplicationListResponse,
    tags=["Multi-Scheme"],
)
def select_schemes_endpoint(
    case_id: str, payload: SelectSchemesRequest, db: Session = Depends(get_db)
):
    """
    Allows the citizen/CSC operator to select multiple eligible/actionable schemes.
    Creates independent application tracks atomically.
    Rejects invalid, duplicate, stale, or not-eligible selections.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    try:
        created_apps = MultiSchemeCoordinator.select_schemes(
            state=state,
            selected_scheme_ids=payload.selected_scheme_ids,
            db=db,
        )
        persist_agent_state(db, state, persist_profile=False)
        all_catalog = {s.scheme_id: s for s in load_all_schemes()}

        return ApplicationListResponse(
            case_id=case_id,
            applications=[
                ApplicationItemResponse(
                    application_id=app.id,
                    case_id=app.case_id,
                    scheme_id=app.scheme_id,
                    scheme_name=all_catalog[app.scheme_id].title_en if app.scheme_id in all_catalog else app.scheme_id,
                    status=app.status,
                    created_at=app.created_at.isoformat() if app.created_at else None,
                    updated_at=app.updated_at.isoformat() if app.updated_at else None,
                )
                for app in created_apps
            ],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@case_router.get(
    "/applications",
    response_model=ApplicationListResponse,
    tags=["Multi-Scheme"],
)
def list_case_applications_endpoint(case_id: str, db: Session = Depends(get_db)):
    """
    Lists all active application tracks for the case.
    """
    case = CaseRepository.get_case_with_relations(db, case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    all_catalog = {s.scheme_id: s for s in load_all_schemes()}
    return ApplicationListResponse(
        case_id=case_id,
        applications=[
            ApplicationItemResponse(
                application_id=app.id,
                case_id=app.case_id,
                scheme_id=app.scheme_id,
                scheme_name=all_catalog[app.scheme_id].title_en if app.scheme_id in all_catalog else app.scheme_id,
                status=app.status,
                created_at=app.created_at.isoformat() if app.created_at else None,
                updated_at=app.updated_at.isoformat() if app.updated_at else None,
            )
            for app in case.applications
        ],
    )


@application_router.get(
    "",
    response_model=ApplicationItemResponse,
    tags=["Multi-Scheme"],
)
def get_application_endpoint(
    case_id: str, application_id: str, db: Session = Depends(get_db)
):
    """
    Retrieves details for a single application track.
    """
    app = ApplicationRepository.get_application(db, application_id)
    if not app or app.case_id != case_id:
        raise HTTPException(status_code=404, detail=f"Application {application_id} not found.")

    all_catalog = {s.scheme_id: s for s in load_all_schemes()}
    return ApplicationItemResponse(
        application_id=app.id,
        case_id=app.case_id,
        scheme_id=app.scheme_id,
        scheme_name=all_catalog[app.scheme_id].title_en if app.scheme_id in all_catalog else app.scheme_id,
        status=app.status,
        created_at=app.created_at.isoformat() if app.created_at else None,
        updated_at=app.updated_at.isoformat() if app.updated_at else None,
    )


@application_router.post(
    "/activate",
    tags=["Multi-Scheme"],
)
def activate_application_endpoint(
    case_id: str, application_id: str, db: Session = Depends(get_db)
):
    """
    Switches conversational active context to this application track without modifying other tracks.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    try:
        scheme_id, app_id = MultiSchemeCoordinator.switch_active_application(state, application_id)
        persist_agent_state(db, state, persist_profile=False)
        return {
            "status": "ACTIVATED",
            "case_id": case_id,
            "active_scheme_id": scheme_id,
            "active_application_id": app_id,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@application_router.post(
    "/status",
    response_model=ApplicationItemResponse,
    tags=["Multi-Scheme"],
)
def update_application_status_endpoint(
    case_id: str,
    application_id: str,
    payload: UpdateApplicationStatusRequest,
    db: Session = Depends(get_db),
):
    """
    Updates the lifecycle status of a specific application track.
    Leaves other tracks for the same case completely unchanged.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    application = require_application(case_id, application_id, db)
    allowed_transitions = {
        "SELECTED": {"PREPARING", "READY_FOR_HANDOFF"},
        "PREPARING": {"READY_FOR_HANDOFF"},
        "READY_FOR_HANDOFF": {"SUBMITTED"},
        "SUBMITTED": {"PENDING"},
        "RECOVERY_COMPLETED": {"PREPARING"},
    }
    next_status = payload.status.value
    if next_status not in allowed_transitions.get(application.status, set()):
        raise HTTPException(status_code=409, detail="That application status transition is unavailable.")
    if next_status == "READY_FOR_HANDOFF" and not handoff_service.verify(state, application_id, db).passed:
        raise HTTPException(status_code=409, detail="Complete pre-submission verification first.")

    try:
        updated_app = MultiSchemeCoordinator.update_application_status(
            state=state,
            application_id=application_id,
            new_status=payload.status.value,
            db=db,
        )
        persist_agent_state(db, state, persist_profile=False)
        all_catalog = {s.scheme_id: s for s in load_all_schemes()}
        return ApplicationItemResponse(
            application_id=updated_app.id,
            case_id=updated_app.case_id,
            scheme_id=updated_app.scheme_id,
            scheme_name=all_catalog[updated_app.scheme_id].title_en if updated_app.scheme_id in all_catalog else updated_app.scheme_id,
            status=updated_app.status,
            created_at=updated_app.created_at.isoformat() if updated_app.created_at else None,
            updated_at=updated_app.updated_at.isoformat() if updated_app.updated_at else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =========================================================================
# PHASE 5: DOCUMENTS & READINESS ENDPOINTS
# =========================================================================

from fastapi import File, Form, UploadFile
from backend.app.schemas.document import (
    ApplicationDocumentChecklistItem,
    ApplicationReadiness,
    DiscrepancyResolutionRequest,
    DocumentDiscrepancyItem,
    DocumentItemResponse,
    DocumentUploadResponse,
    LinkDocumentRequest,
)
from backend.app.services.document_coordinator import DocumentCoordinator

doc_coordinator = DocumentCoordinator()


@application_router.get(
    "/documents",
    tags=["Documents & Readiness"],
)
def get_application_documents_endpoint(
    case_id: str, application_id: str, db: Session = Depends(get_db)
):
    """
    Returns the scheme-specific document checklist and linked documents for an application.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    checklist = doc_coordinator.get_application_checklist(state, application_id, db=db)
    from backend.app.db.repositories.document_repository import DocumentDiscrepancyRepository, DocumentRepository
    docs = DocumentRepository.list_by_application(db, application_id)
    open_discrepancies = {}
    for discrepancy in DocumentDiscrepancyRepository.list_by_application(db, application_id):
        if discrepancy.status == "OPEN":
            open_discrepancies.setdefault(discrepancy.document_id, []).append({
                "discrepancy_id": discrepancy.id,
                "field_name": discrepancy.field_name,
                "profile_value": discrepancy.profile_value,
                "document_value": discrepancy.document_value,
            })

    return {
        "case_id": case_id,
        "application_id": application_id,
        "checklist": checklist,
        "uploaded_documents": [
            {
                "document_id": d.id,
                "document_type": d.document_type,
                "status": d.status,
                "original_filename": d.original_filename,
                "size_bytes": d.size_bytes,
                "sha256": d.sha256_hash,
                "extraction_status": d.extraction_status,
                "verification_status": d.verification_status,
                "extracted_data": d.extracted_data,
                "discrepancies": open_discrepancies.get(d.id, []),
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in docs
        ],
    }


@application_router.post(
    "/documents",
    response_model=DocumentUploadResponse,
    tags=["Documents & Readiness"],
)
async def upload_document_endpoint(
    case_id: str,
    application_id: str,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    requirement_id: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """
    Validates, deduplicates, stores, and attaches an uploaded document to an application.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    content = await file.read()
    try:
        res = doc_coordinator.upload_document(
            state=state,
            application_id=application_id,
            document_type=document_type,
            filename=file.filename or "upload.pdf",
            file_bytes=content,
            mime_type=file.content_type,
            requirement_id=requirement_id,
            db=db,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@application_router.get(
    "/documents/{document_id}",
    dependencies=[Depends(require_document)],
    response_model=DocumentItemResponse,
    tags=["Documents & Readiness"],
)
def get_document_details_endpoint(
    case_id: str, application_id: str, document_id: str, db: Session = Depends(get_db)
):
    """
    Retrieves document metadata, extraction details, and any surfaced discrepancies.
    """
    from backend.app.db.repositories.document_repository import (
        DocumentDiscrepancyRepository,
        DocumentRepository,
    )
    doc = DocumentRepository.get_document(db, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {document_id} not found.")

    discs = DocumentDiscrepancyRepository.list_by_document(db, document_id)
    disc_items = [
        DocumentDiscrepancyItem(
            discrepancy_id=d.id,
            document_id=d.document_id,
            application_id=d.application_id,
            field_name=d.field_name,
            profile_value=d.profile_value,
            document_value=d.document_value,
            discrepancy_type=d.discrepancy_type or "VALUE_MISMATCH",
            status=d.status,
            created_at=d.created_at.isoformat() if d.created_at else None,
            resolved_at=d.resolved_at.isoformat() if d.resolved_at else None,
        )
        for d in discs
    ]

    return DocumentItemResponse(
        document_id=doc.id,
        application_id=doc.application_id,
        requirement_id=doc.requirement_id,
        document_type=doc.document_type,
        status=doc.status,
        original_filename=doc.original_filename,
        size_bytes=doc.size_bytes,
        mime_type=doc.mime_type,
        sha256=doc.sha256_hash,
        extracted_data=doc.extracted_data,
        extraction_status=doc.extraction_status or "PENDING",
        verification_status=doc.verification_status or "PENDING",
        discrepancies=disc_items,
    )


@application_router.post(
    "/documents/{document_id}/process",
    dependencies=[Depends(require_document)],
    response_model=DocumentItemResponse,
    tags=["Documents & Readiness"],
)
def process_document_endpoint(
    case_id: str, application_id: str, document_id: str, db: Session = Depends(get_db)
):
    """
    Processes an uploaded document, extracts fields, and performs comparison against confirmed profile.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    try:
        res = doc_coordinator.process_and_verify_document(
            state=state,
            document_id=document_id,
            application_id=application_id,
            db=db,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@application_router.post(
    "/documents/{document_id}/resolve",
    dependencies=[Depends(require_document)],
    tags=["Documents & Readiness"],
)
def resolve_discrepancy_endpoint(
    case_id: str,
    application_id: str,
    document_id: str,
    payload: DiscrepancyResolutionRequest,
    discrepancy_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Resolves a document discrepancy without auto-rejecting.
    If USE_DOCUMENT is chosen, updates confirmed profile, invalidates stale evaluations, and reevaluates.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    # Find discrepancy ID
    from backend.app.db.repositories.document_repository import DocumentDiscrepancyRepository
    discs = DocumentDiscrepancyRepository.list_by_document(db, document_id)
    target = next((
        d for d in discs if d.application_id == application_id and d.status == "OPEN"
        and (discrepancy_id is None or d.id == discrepancy_id)
    ), None)
    if not target:
        raise HTTPException(status_code=404, detail="No matching open discrepancy found for this document.")

    try:
        res = doc_coordinator.resolve_discrepancy(
            state=state,
            discrepancy_id=target.id,
            resolution=payload.resolution,
            db=db,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@application_router.get(
    "/readiness",
    response_model=ApplicationReadiness,
    tags=["Documents & Readiness"],
)
def get_application_readiness_endpoint(
    case_id: str, application_id: str, db: Session = Depends(get_db)
):
    """
    Calculates and returns deterministic readiness for an application track.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    readiness = doc_coordinator.compute_readiness(state, application_id, db=db)
    return readiness


@application_router.post(
    "/documents/{document_id}/link",
    dependencies=[Depends(require_document)],
    tags=["Documents & Readiness"],
)
def link_document_endpoint(
    case_id: str,
    application_id: str,
    document_id: str,
    payload: LinkDocumentRequest,
    db: Session = Depends(get_db),
):
    """
    Explicitly links an existing document to another application track.
    Application A remains completely isolated and unchanged.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found.")

    try:
        res = doc_coordinator.link_document_to_application(
            state=state,
            source_document_id=document_id,
            target_application_id=payload.target_application_id,
            requirement_id=payload.requirement_id,
            db=db,
        )
        return res
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =========================================================================
# PHASE 6: PRE-SUBMISSION DOSSIER & CSC/VLE HANDOFF
# =========================================================================

@application_router.get("/pre-submission-verification", response_model=PreSubmissionVerification, tags=["Pre-Submission Handoff"])
def pre_submission_verification_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    return handoff_service.verify(state, application_id, db)


def _generate_handoff(case_id: str, application_id: str, db: Session) -> HandoffPackageResponse:
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    try:
        return handoff_service.generate_handoff_package(state, application_id, db)
    except PreSubmissionBlockedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@application_router.post("/reference-sheet", response_model=HandoffPackageResponse, tags=["Pre-Submission Handoff"])
def generate_reference_sheet_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    """Generates the concise reference sheet and its matching dossier snapshot."""
    return _generate_handoff(case_id, application_id, db)


@application_router.post("/dossier", response_model=HandoffPackageResponse, tags=["Pre-Submission Handoff"])
def generate_dossier_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    return _generate_handoff(case_id, application_id, db)


@application_router.post("/handoff-package", response_model=HandoffPackageResponse, tags=["Pre-Submission Handoff"])
def generate_handoff_package_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    return _generate_handoff(case_id, application_id, db)


@application_router.get("/handoff-package", response_model=HandoffPackageResponse, tags=["Pre-Submission Handoff"])
def get_handoff_package_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    package = handoff_service.get_current_package(state, application_id, db)
    if not package:
        raise HTTPException(status_code=404, detail="No current handoff package is available.")
    return package


@application_router.get("/handoff-package/{package_id}/{artifact}", tags=["Pre-Submission Handoff"])
def download_handoff_artifact_endpoint(case_id: str, application_id: str, package_id: str, artifact: str, db: Session = Depends(get_db)):
    """Streams a controlled PDF download and never reveals a server filesystem path."""
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    try:
        path = handoff_service.package_file(state, application_id, package_id, artifact, db)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Requested current package artifact is unavailable.")
    return FileResponse(
        path, media_type="application/pdf", filename=f"yojana-saathi-{artifact}.pdf",
        headers={"Cache-Control": "no-store"},
    )


# Phase 7: external evidence only; no portal polling or submission is performed.
@application_router.post("/rejection", response_model=RecoveryStateResponse, tags=["Rejection Recovery"])
def claim_rejection_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    try: return rejection_recovery_service.claim(db, case_id, application_id)
    except ValueError as exc: raise HTTPException(status_code=409, detail=str(exc))

@application_router.post("/rejection/{event_id}/evidence", tags=["Rejection Recovery"])
def add_rejection_evidence_endpoint(case_id: str, application_id: str, event_id: str, payload: RejectionEvidenceRequest, db: Session = Depends(get_db)):
    try:
        evidence=rejection_recovery_service.evidence(db,case_id,application_id,event_id,payload)
        return {"evidence_id":evidence.id,"application_id":application_id,"status":evidence.status}
    except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc))

@application_router.post("/rejection/{event_id}/decode", response_model=RejectionDecodeResult, tags=["Rejection Recovery"])
def decode_rejection_endpoint(case_id: str, application_id: str, event_id: str, db: Session = Depends(get_db)):
    try: return rejection_recovery_service.decode(db,case_id,application_id,event_id)
    except ValueError as exc: raise HTTPException(status_code=409,detail=str(exc))

@application_router.get("/rejection", response_model=RecoveryStateResponse, tags=["Rejection Recovery"])
@application_router.get("/recovery", response_model=RecoveryStateResponse, tags=["Rejection Recovery"])
def get_recovery_state_endpoint(case_id: str, application_id: str, db: Session = Depends(get_db)):
    try: return rejection_recovery_service.state(db,case_id,application_id)
    except ValueError as exc: raise HTTPException(status_code=404,detail=str(exc))

@application_router.post("/rejection/{event_id}/recovery/action", response_model=RecoveryStateResponse, tags=["Rejection Recovery"])
def recovery_action_endpoint(case_id: str, application_id: str, event_id: str, payload: RecoveryActionRequest, db: Session = Depends(get_db)):
    try: return rejection_recovery_service.recovery_action(db,case_id,application_id,event_id,payload.action,payload.evidence_note)
    except ValueError as exc: raise HTTPException(status_code=409,detail=str(exc))


# =========================================================================
# PHASE 8 — MULTILINGUAL VOICE & AUDIO ENDPOINTS
# =========================================================================

@app.get("/voice", response_class=HTMLResponse, tags=["Voice"])
def voice_ui_endpoint():
    """
    Renders the accessible browser voice interface with client-side SpeechSynthesis TTS,
    recording status indicators, transcript review/editing, and typed text fallback.
    """
    return HTMLResponse(content=VOICE_UI_HTML)


@app.get("/api/voice/languages", response_model=SupportedLanguagesResponse, tags=["Voice"])
@case_router.get("/voice/languages", response_model=SupportedLanguagesResponse, tags=["Voice"])
def get_supported_languages_endpoint(case_id: Optional[str] = None):
    """Returns allowlisted interaction languages (en, hi, te) and browser locale metadata."""
    return SupportedLanguagesResponse(
        supported_languages=SUPPORTED_LANGUAGES,
        languages=LANGUAGE_METADATA,
    )


@case_router.post("/voice", response_model=VoiceTurnResponse, tags=["Voice"])
async def process_voice_turn_endpoint(
    case_id: str,
    audio: UploadFile = File(..., description="Speech audio file (WAV, MP3, WebM, OGG, M4A, FLAC)"),
    language: Optional[str] = Form("en", description="Preferred language code: en, hi, or te"),
    turn_id: Optional[str] = Form(None, description="Optional idempotency turn identifier"),
    answer_field: Optional[str] = Form(None),
    review_id: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """
    Processes citizen voice recording through the existing message and profile pipeline:
    1. Validates audio upload constraints (size <= 10MB, non-executable, audio MIME).
    2. Transcribes speech audio using Groq Whisper.
    3. Passes raw transcript into existing message pipeline (ProfileCoordinator / AgentController).
    4. Evaluates or updates case state without bypassing human confirmation.
    5. Returns structured speakable response for browser SpeechSynthesis.
    """
    state = load_case(db, case_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording received.")

    try:
        response = voice_service.process_voice_turn(
            db=db,
            case_id=case_id,
            audio_bytes=audio_bytes,
            filename=audio.filename or "recording.wav",
            content_type=audio.content_type,
            language=language,
            turn_id=turn_id, answer_field=answer_field, review_id=review_id,
        )
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing voice turn for case {case_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Voice processing failed: {e}")


case_router.include_router(application_router)
app.include_router(case_router)
