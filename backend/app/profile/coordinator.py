"""
Yojana Saathi - Profile Service Coordinator
===========================================
Unified backend entry points for:
- Natural-language user statements, answers, and corrections
- Human / CSC confirmation and rejection
- Direct manual field editing
- Synchronization with AgentState and recomputing gaps
"""

import re
from typing import Any, Dict, Optional
from backend.app.agent.state import AgentState, Contradiction, StageEnum
from backend.app.profile.intake import HINTS, STANDARD_QUESTIONS, field_label
from backend.app.profile.normalizer import AGE_FIELDS, DATE_FIELDS, INCOME_FIELDS, LAND_FIELDS, clean_text, number, normalize_income
from backend.app.profile.confirmation import ConfirmationManager
from backend.app.profile.extractor import ProfileExtractor
from backend.app.profile.patcher import ProfilePatcher
from backend.app.profile.schemas import (
    ConfirmationStatus,
    ProfileConfirmation,
    ProfilePatch,
    SUPPORTED_PROFILE_FIELDS,
)


class ProfileCoordinator:
    """
    Coordinates extraction, patch validation, confirmation, and state synchronization.
    """

    def __init__(self, extractor: Optional[ProfileExtractor] = None):
        self.extractor = extractor or ProfileExtractor()

    def process_user_message(
        self, state: AgentState, message: str, *, allow_inline_decisions: bool = True,
        answer_field: Optional[str] = None, review_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Processes an incoming user message:
        1. Checks for direct confirmation / rejection keywords if awaiting confirmation.
        2. Otherwise extracts structured facts.
        3. Creates a pending confirmation if facts are detected.
        4. Maintains conversation context.
        """
        clean_msg = message.strip()
        lower_msg = clean_text(clean_msg)
        pending = state.pending_confirmation or {}
        if review_id and pending.get("confirmation_id") != review_id:
            raise ValueError("Your answers changed. Please check the latest details.")
        if answer_field and answer_field not in SUPPORTED_PROFILE_FIELDS:
            raise ValueError("Please reopen the question.")
        # Identify the changed item by its old value, but only if it is unique.
        correction = re.fullmatch(r"(?:(?:actually|sorry|no)[, ]+)?(\d{1,3}),? not (\d{1,3})", lower_msg)
        if review_id and correction:
            matches = [c["field"] for c in pending["changes"] if c["proposed"] == int(correction[2])]
            if len(matches) == 1 and matches[0] in AGE_FIELDS:
                answer_field = matches[0]
        if not answer_field and review_id and len(pending.get("changes", [])) == 1:
            if re.match(r"^(?:actually|sorry|no,|correction|i meant|make that)\s", lower_msg):
                answer_field = pending["changes"][0]["field"]
        if answer_field:
            context = [{"speaker": "agent", "field": answer_field, "text": STANDARD_QUESTIONS[answer_field]}]
        elif pending:
            context = []
        else:
            context = state.conversation_history[-2:]

        # Record message in conversation history
        state.conversation_history.append({
            "speaker": "user",
            "text": clean_msg,
            "iteration": state.iteration,
        })

        # 1. Direct confirmation routing if pending confirmation is active
        if state.pending_confirmation:
            confirm_keywords = [
                "confirm", "yes", "yes, confirm", "yes confirm", "i confirm", "correct", "confirm changes",
                "looks good", "ok", "proceed", "yes please", "yeah", "yep",
                "हाँ", "हां", "सही है", "पुष्टि करें", "पुष्टि", "ठीक है",
                "అవును", "ధృవీకరించండి", "సరే", "కరెక్ట్", "అవును ధృవీకరించు", "సరైనది",
            ]
            reject_keywords = [
                "reject", "no", "cancel", "discard", "reject changes",
                "नहीं", "ना", "रद्द करें", "गलत है",
                "కాదు", "రద్దు చేయండి", "తప్పు", "వద్దు",
            ]
            if not answer_field and (lower_msg in confirm_keywords or lower_msg in reject_keywords):
                if not allow_inline_decisions:
                    return {
                        "status": "CONFIRMATION_REQUIRED",
                        "message": "Use the buttons below to save or discard these answers.",
                        "confirmation_required": True,
                        "changes": state.pending_confirmation["changes"],
                    }
                if lower_msg in confirm_keywords:
                    return self.confirm_pending_profile(state)
                return self.reject_pending_profile(state)

        if lower_msg in {"hi", "hello", "hey", "help", "namaste", "नमस्ते", "నమస్కారం"}:
            return {"status": "GREETING", "message": "Tell me about yourself, or choose an answer below. You can skip any question."}

        # 2. Extract structured profile facts using extractor
        extract_text = clean_msg
        if review_id and answer_field in INCOME_FIELDS:
            # A new amount while correcting a review has no implicit period.
            revision = re.sub(r"^(?:(?:actually|sorry|it is|it's|i meant|make that)[, ]+)+", "", lower_msg)
            amount = number(revision)
            if amount is not None and amount > 20:
                extract_text = "salary " + revision
        extraction = self.extractor.extract(
            text=extract_text,
            current_profile=state.profile,
            unresolved_fields=state.missing_information,
            conversation_context=context,
        )

        # A reply may contain both a clear fact and a detail that needs clarification.
        unclear = next((f for f in extraction.ambiguous_fields if f in SUPPORTED_PROFILE_FIELDS), None)
        help_text = HINTS.get(unclear or answer_field, "Try one of the choices or use your own words.")
        options = []
        if unclear in INCOME_FIELDS:
            amount_text = re.split(r"\b(?:income|salary|earns?|makes?|i get|we get)\b(?: is)?[ :]+", clean_text(extract_text))[-1]
            amount_text = re.split(r", | and |\. ", amount_text)[0]
            amount = number(amount_text)
            if amount is not None and 0 < amount <= 20:
                options = [f"{amount:g} lakh a year", f"{amount:g} thousand a month", f"{amount:g} thousand a year"]
                help_text = "Which amount did you mean?"
            else:
                amount, unclear_amount = normalize_income(amount_text)
                if not unclear_amount and amount and not re.search(r"\b(?:per|month|year|monthly|yearly|annual)\b", amount_text):
                    options = [f"₹{amount:,.2f}".removesuffix(".00") + period for period in (" a month", " a year")]
                    help_text = "Is this amount for one month or one year?"
                else:
                    help_text = "How much do you earn? You can say two lakh a year or ₹12,000 a month."
        if unclear in DATE_FIELDS and re.search(r"\b(?:19|20)\d\d\b", lower_msg):
            help_text = "Do you remember the day and month too? You can skip this and check the date later."
        if (unclear or answer_field) in AGE_FIELDS and re.fullmatch(r"(?:19|20)\d\d", lower_msg):
            help_text = "How old were you on your last birthday? You can skip if you’re unsure."
        if answer_field == "state" and not extraction.changes and re.match(r"^(?:i live in|i am from|i'm from|from) ", lower_msg):
            help_text = "Which state is that place in? You can also use a short name like TS or AP."
        if unclear in LAND_FIELDS and not answer_field:
            help_text = "What does that number refer to? For example, say five acres or five years old."

        # Track ambiguous fields
        if extraction.ambiguous_fields:
            for f in extraction.ambiguous_fields:
                if f not in state.uncertain_fields:
                    state.uncertain_fields.append(f)

        # 3. If facts were extracted, create a field-level patch & pending confirmation
        if extraction.changes:
            changes = dict(pending.get("raw_patch", {})) if review_id else {}
            for key, value in extraction.changes.items():
                for aliases in (INCOME_FIELDS, LAND_FIELDS):
                    if key in aliases:
                        for old in aliases:
                            changes.pop(old, None)
                changes[key] = value
            patch = self._prepare_patch(state, changes)
            if not patch.changes:
                return self._unchanged(state)
            confirmation = ConfirmationManager.create_pending_confirmation(
                current_profile=state.profile, patch=patch
            )

            # Detect contradictions
            contradictions = ProfilePatcher.detect_contradictions(state.profile, patch)
            for c in contradictions:
                state.contradictions.append(
                    Contradiction(
                        field=c["field"],
                        existing_value=c["existing_value"],
                        conflicting_value=c["proposed_value"],
                        source_turn_current=state.iteration,
                    )
                )

            # Store pending confirmation in state
            state.pending_confirmation = confirmation.model_dump()
            state.stage = StageEnum.WAITING_FOR_PROFILE_CONFIRMATION.value

            return {
                "status": "CONFIRMATION_REQUIRED",
                "confirmation_required": True,
                "confirmation_id": confirmation.confirmation_id,
                "changes": [c.model_dump() for c in confirmation.changes],
                "ambiguous_fields": extraction.ambiguous_fields,
                "clarification_options": options,
                "needs_confirmation": True,
                "message": (f"I still need help with {field_label(unclear).lower()}. " + help_text
                            if unclear else "Message processed."),
            }

        # 4. If only ambiguity or no facts found
        if extraction.ambiguous_fields:
            return {
                "status": "AMBIGUOUS_INPUT",
                "clarification_options": options,
                "confirmation_required": False,
                "ambiguous_fields": extraction.ambiguous_fields,
                "message": help_text,
            }

        return {
            "status": "NO_FACTS_EXTRACTED",
            "confirmation_required": False,
            "ambiguous_fields": [],
            "message": "Could you clarify? " + help_text,
        }

    @staticmethod
    def _prepare_patch(state, changes):
        # Use an existing alias if present so a correction cannot leave two different incomes.
        normalized = {}
        for key, value in changes.items():
            aliases = next((group for group in (LAND_FIELDS, INCOME_FIELDS) if key in group), {key})
            targets = aliases.intersection(state.profile) or {key}
            for target in sorted(targets):
                if state.profile.get(target) != value:
                    normalized[target] = value
        return ProfilePatch(changes=normalized)

    @staticmethod
    def _unchanged(state):
        if state.pending_confirmation:
            return {"status": "CONFIRMATION_REQUIRED", "confirmation_required": True,
                    "changes": state.pending_confirmation["changes"],
                    "message": "Your earlier answers are still waiting for review. Discard them to start again."}
        return {"status": "UNCHANGED", "confirmation_required": False,
                "message": "That’s already saved. You can continue."}

    def confirm_pending_profile(self, state: AgentState) -> Dict[str, Any]:
        """
        Authoritatively confirms and applies the pending patch to the citizen profile.
        Triggers missing info recalculation and marks eligibility stale if applicable.
        """
        if not state.pending_confirmation:
            return {
                "status": "ERROR",
                "message": "No pending profile confirmation exists.",
            }

        conf_data = state.pending_confirmation
        confirmation = ProfileConfirmation.model_validate(conf_data)

        updated_profile, eligibility_invalidated = ConfirmationManager.apply_confirmation(
            confirmation, state
        )

        # Recompute remaining missing fields against candidate schemes
        missing = state.recompute_missing_information()

        # Update stage based on completeness
        if len(missing) == 0 and len(state.candidate_schemes) > 0:
            state.stage = StageEnum.ELIGIBILITY_READY.value
        else:
            state.stage = StageEnum.PROFILE_CONFIRMED.value

        return {
            "status": "CONFIRMED",
            "confirmed_profile": updated_profile,
            "missing_information": missing,
            "stage": state.stage,
            "eligibility_invalidated": eligibility_invalidated,
            "message": "Profile changes confirmed and applied.",
        }

    def reject_pending_profile(self, state: AgentState) -> Dict[str, Any]:
        """
        Rejects the pending patch. Confirmed profile remains completely untouched.
        """
        if not state.pending_confirmation:
            return {
                "status": "ERROR",
                "message": "No pending profile confirmation exists.",
            }

        conf_data = state.pending_confirmation
        confirmation = ProfileConfirmation.model_validate(conf_data)

        ConfirmationManager.reject_confirmation(confirmation, state)
        state.stage = StageEnum.INTAKE.value if not state.profile else StageEnum.MISSING_INFO_COLLECTION.value

        return {
            "status": "REJECTED",
            "confirmed_profile": state.profile,
            "message": "Proposed profile changes rejected. Confirmed profile unchanged.",
        }

    def apply_manual_edit(
        self,
        state: AgentState,
        field: str,
        value: Any,
        auto_confirm: bool = False,
    ) -> Dict[str, Any]:
        """
        Supports direct manual field editing independently of Gemini.
        Converges on the exact same ProfilePatch and confirmation mechanism.
        """
        if field not in SUPPORTED_PROFILE_FIELDS:
            raise ValueError(f"Field '{field}' is not supported in CitizenProfile schema.")

        parsed = ProfilePatcher.create_patch({field: value})
        if not parsed.changes:
            raise ValueError(HINTS.get(field, f"Please check your answer. {STANDARD_QUESTIONS[field]}"))
        patch = self._prepare_patch(state, parsed.changes)
        if not patch.changes:
            return self._unchanged(state)
        confirmation = ConfirmationManager.create_pending_confirmation(
            current_profile=state.profile, patch=patch
        )

        if auto_confirm:
            # Immediate confirmation for direct authorized edits
            confirmation.status = ConfirmationStatus.CONFIRMED
            updated_profile, eligibility_invalidated = ConfirmationManager.apply_confirmation(
                confirmation, state
            )
            state.recompute_missing_information()
            return {
                "status": "CONFIRMED",
                "confirmed_profile": updated_profile,
                "eligibility_invalidated": eligibility_invalidated,
            }

        # Otherwise stage for confirmation
        state.pending_confirmation = confirmation.model_dump()
        state.stage = StageEnum.WAITING_FOR_PROFILE_CONFIRMATION.value

        return {
            "status": "CONFIRMATION_REQUIRED",
            "confirmation_required": True,
            "confirmation_id": confirmation.confirmation_id,
            "changes": [c.model_dump() for c in confirmation.changes],
        }


# Convenience module-level functions
_default_coordinator = ProfileCoordinator()


def process_user_message(state: AgentState, message: str) -> Dict[str, Any]:
    return _default_coordinator.process_user_message(state, message)


def confirm_pending_profile(state: AgentState) -> Dict[str, Any]:
    return _default_coordinator.confirm_pending_profile(state)


def reject_pending_profile(state: AgentState) -> Dict[str, Any]:
    return _default_coordinator.reject_pending_profile(state)


def apply_manual_edit(
    state: AgentState, field: str, value: Any, auto_confirm: bool = False
) -> Dict[str, Any]:
    return _default_coordinator.apply_manual_edit(state, field, value, auto_confirm=auto_confirm)
