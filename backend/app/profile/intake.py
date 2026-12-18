"""Shared question selection for initial chat, follow-ups, retries and scheme details."""
from backend.app.agent.policies import STANDARD_QUESTIONS, score_missing_field
from backend.app.agent.state import AgentState
from backend.app.profile.normalizer import (
    BOOLEAN_FIELDS, CHOICES, DATE_FIELDS, INCOME_FIELDS, LAND_FIELDS,
)
from backend.app.services.scheme_loader import load_all_schemes

START_FIELDS = ("state", "age", "occupation", "gender")
LABELS = {
    "annual_income_inr": "Yearly family income", "annual_family_income_inr": "Yearly family income",
    "land_acres": "Land area", "land_holding_acres": "Land area", "land_record_date": "Land registration date",
    "land_ownership": "Owns farmland", "cultivates_land": "Farms land", "occupation_type": "Farming role",
    "active_cultivation_status": "Land in use", "occupation": "Work", "is_bpl": "BPL ration card",
    "mgnrega_or_eshram_or_pmjay_cardholder": "MGNREGA, e-Shram or PM-JAY card",
    "farmer_id_status": "Farmer ID", "category": "Pension group", "community": "Community",
    "girl_child_age": "Girl’s age", "guardian_relationship": "Relationship to the girl",
    "existing_ssy_accounts_count": "Existing Sukanya accounts", "lmp_date": "Start of last period",
    "registration_days_after_lmp": "Days until pregnancy registration", "widow_status": "Widow",
    "facing_violence_or_abuse_flag": "Needs support", "pregnancy_or_lactation_status": "Pregnant or breastfeeding",
    "co_borrower_legal_heir": "Co-signer available", "twins_or_triplets_in_second_birth": "Multiple second birth",
    "land_verification_source": "Bhu Bharati verification", "delivery_location_type": "Place of birth",
    "land_or_tenancy_status": "Land use", "enrollment_type": "Insurance enrolment",
    "cultivates_notified_crop": "Crop listed for insurance",
}
HINTS = {
    "age": "You can say 35 or thirty-five.",
    "girl_child_age": "You can say six years or eight months.",
    "groom_age": "Give his age in years, for example 24.",
    "land_ownership": "Only count land you own. You can tell me if you rent it.",
    "cultivates_land": "You can farm your own land or someone else’s.",
    "co_borrower_legal_heir": "This is someone who can sign the loan papers with you.",
    "is_bpl": "Look for BPL or Below Poverty Line on the ration card. You can skip if you’re not sure.",
    **dict.fromkeys(DATE_FIELDS, "For example, 15 May 2018 or 15/05/2018. The day comes first."),
    **dict.fromkeys(INCOME_FIELDS, "You can also say ₹12,000 a month or two lakh a year."),
    **dict.fromkeys(LAND_FIELDS, "You can say two and a half acres or 1 hectare. A number alone means acres."),
    "state": "For example, Telangana, TS or Andhra Pradesh.",
    "occupation": "Choose an option or tell me in your own words.",
    "existing_ssy_accounts_count": "If there are no accounts yet, say none.",
    "registration_days_after_lmp": "You can say 45 days or six weeks. If you gave the start date, you can also tell me the registration date.",
}


def field_label(field):
    return LABELS.get(field, field.replace("_", " ").capitalize())


def prepare_questions(state: AgentState, scheme_id=None, skipped=()):
    """Limit discovery to common details. Only a chosen scheme needs specialist questions."""
    if scheme_id:
        # Focusing the interview does not create an application or change evaluation scope.
        focused = state.model_copy(update={"selected_schemes": [scheme_id]})
        focused.recompute_missing_information()
        state.missing_information = focused.missing_information
        state.unresolved_conditions = focused.unresolved_conditions
    else:
        state.recompute_missing_information()
        if not state.candidate_schemes and not state.selected_schemes:
            state.missing_information = [f for f in START_FIELDS if f in state.missing_information]
    state.missing_information = [f for f in state.missing_information if f not in skipped]
    # A person can volunteer another detail mid-question. Only an explicit skip
    # moves the interview on. The autonomous agent keeps its own repetition guard.
    interview = state.model_copy(update={"asked_questions": []})
    return sorted(state.missing_information, key=lambda f: (-score_missing_field(f, interview), f))


def question_payload(state, scheme_id=None, skipped=(), field=None):
    if state.pending_confirmation:
        return {"has_question": False, "message": "Please check your answers first."}
    fields = prepare_questions(state, scheme_id, skipped)
    if not fields:
        return {"has_question": False, "field": None, "question": None, "quick_replies": [],
                "message": "Check schemes now. You can add more details later."}
    if field not in fields:
        field = fields[0]
    replies = ["Yes", "No"] if field in BOOLEAN_FIELDS else list(CHOICES.get(field, {}))
    if field == "occupation_type" and scheme_id:
        scheme = next(s for s in load_all_schemes() if s.scheme_id == scheme_id)
        for condition in scheme.eligibility.conditions:
            if condition.field == field and condition.op == "in":
                replies = [label for label, value in CHOICES[field].items() if value in condition.value or value == "other"]
    if field == "state":
        replies = ["Telangana", "Andhra Pradesh"]
    if field == "existing_ssy_accounts_count":
        replies = ["None", "1", "2", "3"]
    context = "Information needed to check supported schemes"
    if scheme_id or state.selected_schemes:
        ids = {c["scheme_id"] for c in state.unresolved_conditions if c["field"] == field}
        names = [s.title_en for s in load_all_schemes() if s.scheme_id in ids]
        if names:
            context = "Prerequisite for " + ", ".join(names[:2])
    return {
        "has_question": True, "field": field, "question": STANDARD_QUESTIONS[field],
        "hint": HINTS.get(field, ""), "scheme_context": context,
        "quick_replies": [{"label": label, "text": label} for label in replies],
        "remaining_gaps_count": len(fields),
    }

