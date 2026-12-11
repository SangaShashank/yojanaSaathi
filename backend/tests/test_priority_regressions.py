"""Regressions for case access, profile review, evidence, and scheme rules."""

import sys

import pytest
from fastapi.testclient import TestClient

from backend.app.db.repositories.application_repository import ApplicationRepository
from backend.app.db.repositories.evaluation_repository import SchemeEvaluationRepository
from backend.app.db.repositories.event_repository import EventRepository
from backend.app.db.repositories.profile_repository import ProfileRepository
from backend.app.db.services.state_persistence import load_case
from backend.app.db.session import SessionLocal
from backend.app.main import app
from backend.app.services.eligibility_engine import evaluate_eligibility
from backend.app.services.scheme_loader import get_scheme
from backend.scripts import case_admin
from backend.tests.test_documents_and_readiness import make_sample_pdf


def create_case(client):
    response = client.post("/api/cases", json={})
    assert response.status_code == 201
    return response.json()


def create_application(case_id, scheme_id="ts_kalyana_lakshmi_001", status="SELECTED"):
    with SessionLocal() as db:
        return ApplicationRepository.create_application(db, case_id, scheme_id, status).id


def proposal_body(proposal):
    return {"confirmation_id": proposal["confirmation_id"], "expected_version": proposal["profile_version"]}


def test_case_key_is_scoped_and_delegation_can_be_revoked():
    with TestClient(app) as owner, TestClient(app) as operator:
        case = create_case(owner)
        other = create_case(owner)
        url = f"/api/cases/{case['case_id']}"
        assert operator.get(f"{url}/profile").status_code == 401
        wrong_key = {"Authorization": f"Bearer {other['access_key']}"}
        assert operator.get(f"{url}/profile", headers=wrong_key).status_code == 403
        grant = owner.post(f"{url}/access/operator")
        assert grant.status_code == 200
        assert operator.post(f"{url}/access/session", json=grant.json()).status_code == 200
        assert operator.get(url).json()["access_role"] == "operator"
        assert operator.get(f"{url}/profile").status_code == 200
        assert operator.post(f"{url}/access/operator").status_code == 403
        assert owner.delete(f"{url}/access/operator").status_code == 204
        assert operator.get(f"{url}/profile").status_code == 403


def test_document_upload_requires_verification_and_document_scope():
    with TestClient(app) as client:
        case_id = create_case(client)["case_id"]
        other_case_id = create_case(client)["case_id"]
        application = create_application(case_id)
        other_application = create_application(other_case_id)
        case_url = f"/api/cases/{case_id}"
        with SessionLocal() as db:
            profile = {"name": "Review Person", "annual_income_inr": 80000}
            ProfileRepository.upsert_profile(db, case_id, profile, "test")
        documents_url = f"{case_url}/applications/{application}/documents"
        uploaded = client.post(
            documents_url, data={"document_type": "income_certificate"},
            files={"file": ("income.pdf", make_sample_pdf("Name: Review Person"), "application/pdf")},
        )
        assert uploaded.status_code == 200
        document_id = uploaded.json()["document_id"]
        result = client.post(f"{documents_url}/{document_id}/process")
        assert result.json()["extraction_status"] == "SUCCESS"
        assert result.json()["verification_status"] == "NOT_VERIFIED"
        details = client.get(documents_url).json()["uploaded_documents"][0]
        assert details["extracted_data"] == {"name": "Review Person"}
        wrong_url = f"/api/cases/{other_case_id}/applications/{other_application}/documents/{document_id}"
        assert client.get(wrong_url).status_code == 404
        assert client.post(f"{wrong_url}/process").status_code == 404
        assert client.post(
            f"{documents_url}/{document_id}/link", json={"target_application_id": other_application},
        ).status_code == 400


def test_stale_proposal_and_version_cannot_be_reviewed():
    with TestClient(app) as client:
        url = f"/api/cases/{create_case(client)['case_id']}"
        first = client.post(f"{url}/messages", json={"message": "I am 42 years old"}).json()
        second = client.post(f"{url}/messages", json={"message": "I am female"}).json()
        assert client.post(f"{url}/profile/confirm", json=proposal_body(first)).status_code == 409
        assert client.post(f"{url}/profile/reject", json=proposal_body(first)).status_code == 409
        wrong_version = {**proposal_body(second), "expected_version": second["profile_version"] + 1}
        assert client.post(f"{url}/profile/confirm", json=wrong_version).status_code == 409
        assert client.post(f"{url}/profile/confirm", json=proposal_body(second)).status_code == 200
        current = client.get(f"{url}/profile").json()
        assert current["pending_confirmation"] is None
        assert current["confirmed_profile"] == {"gender": "female"}


def test_confirmation_advances_agent_and_persists_its_question_and_evaluation():
    with TestClient(app) as client:
        scheme_id = "soil_health_card_001"
        case = client.post("/api/cases", json={"candidate_schemes": [scheme_id]}).json()
        url = f"/api/cases/{case['case_id']}"
        pending = client.post(f"{url}/messages", json={"message": "I am female"}).json()
        first_turn = client.post(f"{url}/profile/confirm", json=proposal_body(pending)).json()
        assert first_turn["agent_action"] == "ASK_QUESTION"
        assert first_turn["agent_question"]["field"] == "cultivates_land"
        assert client.get(url).json()["stage"] == "WAITING_FOR_USER_INPUT"

        reply = first_turn["agent_question"]["quick_replies"][0]["text"]
        pending = client.post(f"{url}/messages", json={"message": reply}).json()
        last_turn = client.post(f"{url}/profile/confirm", json=proposal_body(pending)).json()
        assert last_turn["agent_action"] == "RUN_ELIGIBILITY"
        assert last_turn["agent_question"] is None
        outcomes = client.get(f"{url}/schemes").json()["schemes"]
        assert [(item["scheme_id"], item["outcome"]) for item in outcomes] == [(scheme_id, "FULLY_ELIGIBLE")]
        events = client.get(f"{url}/activity").json()["events"]
        assert {"ASK_QUESTION", "RUN_ELIGIBILITY"} <= {event["action"] for event in events}


def test_active_application_is_restored_after_loading_a_case():
    with TestClient(app) as client, TestClient(app) as other_browser:
        case = create_case(client)
        case_id = case["case_id"]
        url = f"/api/cases/{case_id}"
        first = create_application(case_id)
        second = create_application(case_id, scheme_id="soil_health_card_001")
        assert client.get(url).json()["active_application_id"] == first
        assert client.post(f"{url}/applications/{second}/activate").status_code == 200
        # A different browser should reload the same active track.
        auth = {"Authorization": f"Bearer {case['access_key']}"}
        assert other_browser.get(url, headers=auth).json()["active_application_id"] == second
        with SessionLocal() as db:
            assert load_case(db, case_id).active_scheme_id == "soil_health_card_001"


def test_confirmation_rolls_back_profile_evaluation_and_proposal_on_audit_failure(monkeypatch):
    with TestClient(app, raise_server_exceptions=False) as client:
        case_id = create_case(client)["case_id"]
        url = f"/api/cases/{case_id}"
        with SessionLocal() as db:
            ProfileRepository.upsert_profile(db, case_id, {"age": 41}, "old-fingerprint")
            evaluation = SchemeEvaluationRepository.record_evaluation(
                db, case_id, "soil_health_card_001", profile_fingerprint="old-fingerprint",
                outcome="INCOMPLETE / UNKNOWN", reasons={},
            )
        proposal = client.post(f"{url}/messages", json={"message": "I am 42 years old"}).json()

        def fail_audit(**kwargs):
            raise RuntimeError("Audit persistence failed")

        with monkeypatch.context() as patch:
            patch.setattr(EventRepository, "record_agent_event", fail_audit)
            assert client.post(f"{url}/profile/confirm", json=proposal_body(proposal)).status_code == 500
        with SessionLocal() as db:
            assert load_case(db, case_id).pending_confirmation["confirmation_id"] == proposal["confirmation_id"]
            assert ProfileRepository.get_by_case_id(db, case_id).profile_data == {"age": 41}
            assert SchemeEvaluationRepository.list_active_for_case(db, case_id)[0].id == evaluation.id
        assert client.post(f"{url}/profile/confirm", json=proposal_body(proposal)).status_code == 200


def test_recovery_api_uses_evidence_and_preserves_event_across_retries():
    with TestClient(app) as client:
        case_id = create_case(client)["case_id"]
        application = create_application(case_id, status="PENDING")
        base = f"/api/cases/{case_id}/applications/{application}"
        for status in ("APPROVED", "REJECTED", "COMPLETED"):
            assert client.post(f"{base}/status", json={"status": status}).status_code == 409
        claim = client.post(f"{base}/rejection").json()
        assert client.post(f"{base}/rejection").json()["event_id"] == claim["event_id"]
        event = f"{base}/rejection/{claim['event_id']}"
        assert client.post(f"{event}/decode").status_code == 409
        evidence = {"source_type": "PORTAL_TEXT", "raw_text": "Official notice: invalid IFSC"}
        assert client.post(f"{event}/evidence", json=evidence).status_code == 200
        assert client.post(f"{event}/decode").json()["categories"] == ["INVALID_BANK_OR_IFSC"]
        recovery = client.get(f"{base}/recovery").json()
        assert recovery["event_id"] == claim["event_id"]
        assert "RESOLVE_REJECTION" in recovery["available_actions"]


def test_trusted_approval_requires_and_records_a_reference(monkeypatch):
    with TestClient(app) as client:
        case_id = create_case(client)["case_id"]
        application = create_application(case_id, status="PENDING")
        arguments = [
            "case_admin", "record-approval", case_id, application,
            "--source", "PORTAL", "--reviewed-by", "reviewer",
        ]
        monkeypatch.setattr(sys, "argv", arguments + ["--reference", " "])
        with pytest.raises(SystemExit):
            case_admin.main()
        monkeypatch.setattr(sys, "argv", arguments + ["--reference", "TEST-NOTICE-1"])
        case_admin.main()
        with SessionLocal() as db:
            assert ApplicationRepository.get_application(db, application).status == "APPROVED"
            event, = EventRepository.list_application_events(db, application)
            assert event.event_type == "OFFICIAL_APPROVAL_RECORDED"
            assert event.event_data["reference"] == "TEST-NOTICE-1"


@pytest.mark.parametrize(("guardian", "accounts", "exception", "expected"), [
    ("neighbor", 1, None, "NOT_ELIGIBLE"),
    ("parent", 3, True, "FULLY_ELIGIBLE"),
    ("parent", 3, False, "NOT_ELIGIBLE"),
    ("legal guardian", 3, None, "INCOMPLETE / UNKNOWN"),
    ("parent", 4, True, "NOT_ELIGIBLE"),
])
def test_bundled_ssy_requires_guardianship_and_applies_the_multiple_birth_limit(guardian, accounts, exception, expected):
    scheme = get_scheme("sukanya_samriddhi_001")
    profile = {
        "girl_child_age": 3, "guardian_relationship": guardian, "existing_ssy_accounts_count": accounts,
        "twins_or_triplets_in_second_birth": exception,
    }
    assert evaluate_eligibility(profile, scheme).outcome.value == expected
