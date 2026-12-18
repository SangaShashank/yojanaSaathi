"""Conversational contracts shared by typed messages, speech and manual corrections."""
import pytest
from fastapi.testclient import TestClient

from backend.app.agent.state import AgentState
from backend.app.main import app
from backend.app.profile.coordinator import ProfileCoordinator
from backend.app.profile.extractor import ProfileExtractor
from backend.app.profile.intake import question_payload
from backend.app.profile.normalizer import BOOLEAN_FIELDS, CHOICES
from backend.app.schemas.profile import CitizenProfile
from backend.app.services.scheme_loader import load_all_schemes


def answer(key, text):
    return ProfileExtractor(use_llm=False).extract(text, conversation_context=[{"speaker": "agent", "field": key}])


@pytest.mark.parametrize("key,text,expected", [
    ("age", "forty-two", 42), ("age", "मेरी उम्र ४२ साल है", 42), ("age", "౪౨", 42),
    ("age", "I’m 38", 38), ("girl_child_age", "six years", 6),
    ("annual_family_income_inr", "Rs. 2,40,000", 240000),
    ("annual_family_income_inr", "₹12,500 per month", 150000),
    ("annual_income_inr", "two lakh fifty thousand", 250000),
    ("annual_income_inr", "I get 12k a month", 144000),
    ("annual_income_inr", "1.8 LPA", 180000),
    ("annual_income_inr", "दो लाख", 200000),
    ("annual_income_inr", "రెండు లక్షలు", 200000),
    ("annual_income_inr", "no income", 0),
    ("land_acres", "two and a half", 2.5), ("land_acres", "I have five", 5),
    ("land_holding_acres", "2 hectares", 4.94), ("land_acres", "20 guntas", .5),
    ("land_record_date", "1st Feb 2018", "2018-02-01"),
    ("land_record_date", "1/2/2018", "2018-02-01"),
    ("state", "I live in A.P.", "Andhra Pradesh"), ("state", "తెలంగాణ", "Telangana"),
    ("occupation", "I work as a carpenter", "carpenter"),
    ("occupation", "My job is repairing bicycles", "repairing bicycles"),
    ("land_ownership", "I don't own any land", False),
    ("land_ownership", "లేదు", False), ("land_ownership", "haan", True),
    ("farmer_id_status", "I don't have a Farmer ID", "not_registered"),
    ("is_bpl", "नहीं", False), ("existing_ssy_accounts_count", "none", 0),
    ("co_borrower_legal_heir", "No, I do not have a co-borrower", False),
])
def test_everyday_answers(key, text, expected):
    assert answer(key, text).changes == {key: expected}


@pytest.mark.parametrize("key,text", [
    ("age", "My daughter is six"), ("age", "2024"), ("age", "35 or 36"), ("age", "-12"),
    ("age", "3.5"), ("age", "2 lakh"), ("gender", "I'm from Telangana"),
    ("annual_income_inr", "2"), ("annual_income_inr", "₹12,34"), ("annual_income_inr", "-2 lakh"),
    ("annual_income_inr", "between 12 and 15 lakh"), ("land_acres", "3 acres or 4 acres"),
    ("land_record_date", "31/2/2018"), ("land_ownership", "I don't know"),
    ("occupation", "I need farming schemes"), ("occupation", "I am not a farmer"),
    ("is_bpl", "No, I do not have a Farmer ID"),
])
def test_never_guess_or_reassign(key, text):
    assert key not in answer(key, text).changes


def test_every_choice_round_trips_to_one_field():
    for key, choices in CHOICES.items():
        for label, value in choices.items():
            assert answer(key, label).changes == {key: value}
    for key in BOOLEAN_FIELDS:
        assert answer(key, "Yes").changes == {key: True}
        assert answer(key, "No").changes == {key: False}


def test_area_and_job_are_not_proof_of_ownership_or_tenure():
    p = CitizenProfile(occupation="farmer", land_holding_acres=4)
    assert not p.is_field_known("land_ownership")
    assert not p.is_field_known("occupation_type")


def test_alias_correction_keeps_one_income_and_does_not_save_until_review():
    state = AgentState(profile={"annual_family_income_inr": 240000, "age": 36})
    coordinator = ProfileCoordinator(ProfileExtractor(use_llm=False))
    result = coordinator.process_user_message(state, "My income is ₹12,000 per month")
    assert result["changes"] == [{"field": "annual_family_income_inr", "previous": 240000, "proposed": 144000}]
    assert state.profile["annual_family_income_inr"] == 240000
    coordinator.confirm_pending_profile(state)
    assert state.profile == {"annual_family_income_inr": 144000, "age": 36}


def test_scoped_questions_only_ask_for_real_missing_details():
    state = AgentState(profile={"age": 64, "occupation_type": "tenant_farmer"})
    assert question_payload(state, "kcc_001")["field"] == "co_borrower_legal_heir"
    state.profile["age"] = 35
    assert not question_payload(state, "kcc_001")["has_question"]
    state.profile["land_ownership"] = False
    assert not question_payload(state, "pm_kisan_001")["has_question"]
    assert not question_payload(state, "soil_health_card_001", ["cultivates_land"])["has_question"]
    assert "cultivates_land" not in state.profile


def test_all_scheme_interviews_finish_without_asking_for_internal_keys():
    values = {
        "age": 30, "gender": "female", "state": "Telangana", "occupation": "farmer",
        "occupation_type": "landowner", "community": "sc", "residence_type": "rural",
        "annual_family_income_inr": 100000, "land_acres": 2, "land_record_date": "2018-03-21",
        "farmer_id_status": "registered", "land_verification_source": "bhu_bharati_portal",
        "land_or_tenancy_status": "landowner", "crop_season": "rabi", "enrollment_type": "voluntary",
        "category": "widow", "marriage_status": "pending", "groom_age": 32,
        "lmp_date": "2022-04-01", "registration_days_after_lmp": 50,
        "delivery_location_type": "government_hospital_or_phc", "existing_ssy_accounts_count": 0,
        "guardian_relationship": "parent", "girl_child_age": 5,
    }
    for scheme in load_all_schemes():
        state = AgentState()
        while (question := question_payload(state, scheme.scheme_id))["has_question"]:
            key = question["field"]
            assert key not in state.profile and "_" not in question["question"]
            state.profile[key] = True if key in BOOLEAN_FIELDS else values[key]


def test_http_correction_refresh_rejection_and_long_interview():
    with TestClient(app) as client:
        case = client.post("/api/cases", json={}).json()
        url = "/api/cases/" + case["case_id"]

        def send(text, **kwargs):
            return client.post(url + "/messages", json={"message": text, **kwargs}).json()

        def review(proposal, decision="confirm"):
            return client.post(url + "/profile/" + decision, json={
                "confirmation_id": proposal["confirmation_id"], "expected_version": proposal["profile_version"],
            })

        initial = send("I am forty, a farmer from Telangana and earn 15k a month")
        revised = send("actually 42", answer_field="age", review_id=initial["confirmation_id"])
        assert review(initial).status_code == 409
        current = client.get(url + "/profile").json()
        assert current["confirmed_profile"] == {}
        assert current["pending_confirmation"]["raw_patch"] == {
            "age": 42, "occupation": "farmer", "state": "Telangana", "annual_income_inr": 180000,
        }
        assert review(revised).json()["agent_question"]["field"] == "gender"
        assert not send("I am 42")["confirmation_required"]
        assert not send("2", answer_field="annual_income_inr")["confirmation_required"]
        assert client.post(url + "/profile/edit", json={"field": "age", "value": "2000"}).status_code == 400
        assert review(send("male", answer_field="gender"), "reject").status_code == 200
        for age in range(43, 54):
            response = review(send(str(age), answer_field="age")).json()
            assert response["agent_question"]["field"] == "gender"
        assert client.get(url + "/profile").json()["confirmed_profile"]["age"] == 53



def test_provider_fallback_is_bounded_and_only_sees_the_current_question(monkeypatch):
    from unittest.mock import Mock
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "alternative")
    extractor = ProfileExtractor(use_llm=False)
    extractor.use_llm = True
    extractor._client = Mock()
    generate = extractor._client.models.generate_content
    generate.side_effect = [
        TimeoutError(),
        Mock(text='{"changes":{"occupation":"bicycle repair","age":77},"explicitly_stated_fields":["occupation"]}'),
    ]
    result = extractor.extract("I fix bicycles", current_profile={"name": "Private Person"},
                               conversation_context=[{"speaker": "agent", "text": "What work do you do?", "field": "occupation"}])
    assert result.changes == {"occupation": "bicycle repair"}
    assert generate.call_count == 2
    assert generate.call_args.kwargs["model"] == "alternative"
    assert "Private Person" not in generate.call_args.kwargs["contents"]
    assert "What work do you do?" in generate.call_args.kwargs["contents"]


def test_voice_accepts_a_single_digit_and_never_invents_document_verification(monkeypatch):
    from backend.app.main import voice_service
    from backend.app.integrations.groq import MockSpeechToTextProvider
    from backend.app.services.voice_service import VoiceService
    state = AgentState(profile={"land_holding_acres": 3}, candidate_schemes=["pm_kisan_001"])
    assert "is verified" not in VoiceService._document_summary(None, state, "en")
    monkeypatch.setattr(voice_service, "stt_provider", MockSpeechToTextProvider(mock_transcript="0"))
    with TestClient(app) as client:
        url = "/api/cases/" + client.post("/api/cases", json={}).json()["case_id"]
        result = client.post(url + "/voice", data={"answer_field": "existing_ssy_accounts_count"},
                             files={"audio": ("zero.wav", b"mock audio", "audio/wav")}).json()
        assert result["changes"][0]["proposed"] == 0
        assert client.get(url + "/profile").json()["confirmed_profile"] == {}


def test_short_answer_plus_extra_information():
    assert answer("age", "42, farmer from Telangana").changes == {
        "age": 42, "occupation": "farmer", "state": "Telangana",
    }
    assert answer("land_ownership", "I don't own farmland").changes == {"land_ownership": False}


def test_clarification_choices_are_never_saved_without_selection():
    coordinator = ProfileCoordinator(ProfileExtractor(use_llm=False))
    state = AgentState()
    result = coordinator.process_user_message(state, "about two", answer_field="annual_family_income_inr")
    assert result["status"] == "AMBIGUOUS_INPUT"
    assert not state.profile and not state.pending_confirmation
    for option, expected in zip(result["clarification_options"], [200000, 24000, 2000], strict=True):
        assert answer("annual_family_income_inr", option).changes == {"annual_family_income_inr": expected}



@pytest.mark.parametrize("key,reply,expected", [
    ("age", "I turned 36 last month", 36),
    ("age", "meri umar 32 saal hai", 32),
    ("age", "I’m 36 not 35", 36),
    ("occupation", "I sew clothes at home", "tailor"),
    ("occupation", "main ghar ka kaam karti hun", "homemaker"),
    ("occupation", "I work in a shop", "shop_worker"),
    ("gender", "mahila", "female"),
    ("state", "నేను తెలంగాణలో ఉంటాను", "Telangana"),
    ("land_ownership", "yes, it’s in my name", True),
    ("land_ownership", "No, the land belongs to my uncle", False),
    ("land_or_tenancy_status", "I rent the land", "tenant_farmer"),
    ("land_record_date", "15th of June 2018", "2018-06-15"),
    ("farmer_id_status", "yes, I got it last year", "registered"),
    ("occupation_type", "I own the land and farm it myself", "landowning_farmer"),
    ("co_borrower_legal_heir", "my son will sign with me", True),
    ("co_borrower_legal_heir", "my son can't sign", False),
    ("girl_child_age", "She is eight months old", 0),
    ("girl_child_age", "My daughter is 18 months old", 1),
    ("guardian_relationship", "I'm her dad", "father"),
    ("guardian_relationship", "I am her mother", "mother"),
    ("existing_ssy_accounts_count", "not yet", 0),
    ("existing_ssy_accounts_count", "this would be our first account", 0),
    ("existing_ssy_accounts_count", "we have just one account", 1),
    ("marriage_status", "my wedding is next month", "pending"),
    ("annual_family_income_inr", "our family makes 12000 per month", 144000),
])
def test_walkthrough_replies(key, reply, expected):
    assert answer(key, reply).changes == {key: expected}


def test_tenancy_negation_and_third_party_guards():
    details = answer("land_ownership", "I grow rice on two acres of rented land").changes
    assert details == {"land_holding_acres": 2, "cultivates_land": True}
    assert answer("land_ownership", "I am a farmer but I don't own land").changes == {
        "occupation": "farmer", "land_ownership": False,
    }
    assert "land_ownership" not in answer("land_ownership", "I rent the land").changes
    assert "occupation" not in answer("occupation", "I need a Kisan Credit Card").changes
    assert not answer("girl_child_age", "she turns six next year").changes
    assert "girl_child_age" not in answer("girl_child_age", "I am 36").changes
    assert not answer("land_record_date", "registered in 2017").changes
    assert answer("age", "I am a 35-year-old woman").changes == {"age": 35, "gender": "female"}


def test_choices_match_the_farming_question_and_sukanya_starts_with_the_child():
    for scheme, included, excluded in [
        ("kcc_001", "I farm my own land", "Landowner"),
        ("ts_rythu_bharosa_001", "Landowner", "I farm my own land"),
    ]:
        choices = question_payload(AgentState(profile={"state": "Telangana", "age": 45}), scheme)
        labels = [r["label"] for r in choices["quick_replies"]]
        assert included in labels and excluded not in labels and "None of these" in labels
    assert question_payload(AgentState(), "sukanya_samriddhi_001")["field"] == "girl_child_age"


def test_salary_period_and_age_correction_keep_other_answers_pending():
    with TestClient(app) as client:
        url = "/api/cases/" + client.post("/api/cases", json={}).json()["case_id"]

        def reply(text, review=None):
            body = {"message": text}
            if review:
                body.update(answer_field="annual_income_inr", review_id=review["confirmation_id"])
            response = client.post(url + "/messages", json=body)
            assert response.status_code == 200
            return response.json()

        result = reply("I am 26 from Andhra Pradesh and my salary is 12500")
        assert result["clarification_options"] == ["₹12,500 a month", "₹12,500 a year"]
        assert {c["field"] for c in result["changes"]} == {"age", "state"}
        correction = reply("sorry 28 not 26", result)
        final = reply(result["clarification_options"][0], correction)
        expected = {"state": "Andhra Pradesh", "age": 28, "annual_income_inr": 150000}
        before = client.get(url + "/profile").json()
        assert before["confirmed_profile"] == {}
        assert before["pending_confirmation"]["raw_patch"] == expected
        saved = client.post(url + "/profile/confirm", json={
            "confirmation_id": final["confirmation_id"], "expected_version": final["profile_version"],
        }).json()
        assert saved["agent_question"]["field"] == "occupation"
        assert client.get(url + "/profile").json()["confirmed_profile"] == expected


def test_mixed_reply_and_salary_revision_ask_for_clarification():
    agent = ProfileCoordinator(ProfileExtractor(use_llm=False))
    state = AgentState()
    result = agent.process_user_message(state, "I am from Telangana. I earn about two", answer_field="state")
    assert result["clarification_options"] == ["2 lakh a year", "2 thousand a month", "2 thousand a year"]
    assert state.pending_confirmation["raw_patch"] == {"state": "Telangana"}
    state = AgentState()
    result = agent.process_user_message(state, "I earn 12 thousand a month")
    revised = agent.process_user_message(state, "actually it is 15 thousand", review_id=result["confirmation_id"])
    assert revised["clarification_options"] == ["₹15,000 a month", "₹15,000 a year"]
    assert not state.profile


def test_voice_mixed_answer_offers_the_same_period_choices(monkeypatch):
    from backend.app.main import voice_service
    from backend.app.integrations.groq import MockSpeechToTextProvider
    monkeypatch.setattr(voice_service, "stt_provider", MockSpeechToTextProvider(
        mock_transcript="I live in Telangana and my salary is 15000",
    ))
    with TestClient(app) as client:
        url = "/api/cases/" + client.post("/api/cases", json={}).json()["case_id"]
        result = client.post(url + "/voice", data={"answer_field": "state"},
                             files={"audio": ("voice.wav", b"mock audio", "audio/wav")}).json()
        assert result["ambiguous_fields"] == ["annual_income_inr"]
        assert result["clarification_options"] == ["₹15,000 a month", "₹15,000 a year"]
        assert client.get(url + "/profile").json()["confirmed_profile"] == {}


def test_registration_date_and_weeks_are_converted_from_confirmed_details_only():
    field = "registration_days_after_lmp"
    assert answer(field, "after six weeks").changes == {field: 42}
    agent = ProfileCoordinator(ProfileExtractor(use_llm=False))
    state = AgentState(profile={"lmp_date": "2022-01-01"})
    for invalid in ("2022", "registered in 2022", "registered on 30 Dec 2021", "registered on 30 Feb 2022"):
        assert not agent.process_user_message(state, invalid, answer_field=field)["confirmation_required"]
    assert not answer(field, "registered on 12 Feb 2022").changes
    result = agent.process_user_message(state, "registered on 12 Feb 2022", answer_field=field)
    assert result["changes"] == [{"field": field, "previous": None, "proposed": 42}]
    assert field not in state.profile
