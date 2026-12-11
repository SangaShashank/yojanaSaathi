"""Evidence-backed rejection and recovery for a single application."""

import hashlib

from backend.app.db.models.application import Application
from backend.app.db.models.rejection import RejectionDecode, RejectionEvidence, RejectionEvent, RecoveryActionRecord
from backend.app.db.repositories.event_repository import EventRepository
from backend.app.schemas.rejection import RejectionDecodeResult, RejectionEvidenceRequest, RecoveryStateResponse
from backend.app.services.rejection_decoder import RejectionDecoder


EVIDENCE_SOURCES = {"SMS", "SCREENSHOT", "LETTER", "PORTAL_TEXT", "CODE", "MANUAL_ENTRY"}
RECOVERY_ACTIONS = (
    "REQUEST_RECOVERY_DOCUMENT", "REQUEST_RECOVERY_CLARIFICATION",
    "REASSESS_APPLICATION", "RESOLVE_REJECTION",
)


class RejectionRecoveryService:
    @staticmethod
    def _application(db, case_id, app_id, *, lock=False):
        query = db.query(Application).filter_by(id=app_id, case_id=case_id)
        if lock:
            query = query.with_for_update()
        app = query.first()
        if not app:
            raise ValueError("Application does not belong to this case.")
        return app

    @staticmethod
    def _latest_event(db, app_id):
        return db.query(RejectionEvent).filter_by(application_id=app_id).order_by(
            RejectionEvent.received_at.desc(), RejectionEvent.id.desc()
        ).first()

    def _current_event(self, db, app_id, event_id):
        event = self._latest_event(db, app_id)
        if not event or event.id != event_id:
            raise ValueError("Rejection event is no longer current for this application.")
        return event

    def claim(self, db, case_id, app_id):
        app = self._application(db, case_id, app_id, lock=True)
        if app.status in {"APPROVED", "COMPLETED"}:
            raise ValueError("A completed or approved application cannot enter rejection recovery.")
        event = self._latest_event(db, app_id)
        if not event or event.recovery_status == "RECOVERY_COMPLETED":
            event = RejectionEvent(application_id=app_id)
            db.add(event)
            db.flush()
            app.status = "REJECTION_EVIDENCE_REQUIRED"
            for event_type in ("REJECTION_CLAIMED", "REJECTION_EVIDENCE_REQUESTED"):
                EventRepository.record_application_event(
                    db, app_id, event_type, {"rejection_event_id": event.id}, commit=False,
                )
            db.commit()
        return self.state(db, case_id, app_id)

    def evidence(self, db, case_id, app_id, event_id, payload: RejectionEvidenceRequest):
        self._application(db, case_id, app_id, lock=True)
        event = self._current_event(db, app_id, event_id)
        if payload.source_type not in EVIDENCE_SOURCES:
            raise ValueError("Unsupported evidence source type.")
        notice = (payload.raw_text or "").strip()
        code = (payload.rejection_code or "").strip()
        if not notice and not code:
            raise ValueError("Official evidence text or code is required.")

        digest = hashlib.sha256((notice + chr(0) + code).encode()).hexdigest()
        original = db.get(RejectionEvidence, event.evidence_id) if event.evidence_id else None
        if original and original.content_hash == digest:
            return original
        if event.recovery_status not in {"REJECTION_EVIDENCE_REQUIRED", "REJECTION_EVIDENCE_RECEIVED"}:
            raise ValueError("Evidence cannot replace a decoded rejection.")
        evidence = db.query(RejectionEvidence).filter_by(application_id=app_id, content_hash=digest).first()
        if not evidence:
            evidence = RejectionEvidence(
                rejection_event_id=event.id, application_id=app_id, source_type=payload.source_type,
                raw_text=notice or None, rejection_code=code or None, content_hash=digest,
                provided_by=payload.provided_by, status="RECEIVED",
            )
            db.add(evidence)
            db.flush()
        event.evidence_id = evidence.id
        event.status = "REJECTION_EVIDENCE_RECEIVED"
        event.recovery_status = "REJECTION_EVIDENCE_RECEIVED"
        EventRepository.record_application_event(
            db, app_id, "REJECTION_EVIDENCE_RECEIVED",
            {"rejection_event_id": event.id, "evidence_id": evidence.id, "source_type": payload.source_type},
            commit=False,
        )
        db.commit()
        return evidence

    def decode(self, db, case_id, app_id, event_id):
        app = self._application(db, case_id, app_id, lock=True)
        event = self._current_event(db, app_id, event_id)
        if not event.evidence_id:
            raise ValueError("Rejection evidence is required before decoding.")
        evidence = db.get(RejectionEvidence, event.evidence_id)
        current = db.query(RejectionDecode).filter_by(evidence_id=evidence.id, is_current=True).first()
        if current:
            result = self._decode_model(current)
        else:
            result = RejectionDecoder.decode(evidence.id, evidence.raw_text, evidence.rejection_code)
            db.add(RejectionDecode(
                evidence_id=evidence.id, status=result.status, categories={"items": result.categories},
                matched_codes={"items": result.matched_codes}, matched_signals={"items": result.matched_signals},
                is_current=True,
            ))
        if event.recovery_status != "REJECTION_EVIDENCE_RECEIVED":
            return result
        supported = result.status == "SUPPORTED"
        event.decoded_status = result.status
        event.status = "REJECTED" if supported else "HUMAN_VERIFICATION_REQUIRED"
        event.recovery_status = "RECOVERY_REQUIRED" if supported else "HUMAN_VERIFICATION_REQUIRED"
        app.status = event.status
        EventRepository.record_application_event(
            db, app_id, "REJECTION_DECODED",
            {"rejection_event_id": event.id, "status": result.status, "categories": result.categories},
            commit=False,
        )
        if result.requires_human_verification:
            EventRepository.record_application_event(
                db, app_id, "REJECTION_ESCALATED", {"rejection_event_id": event.id}, commit=False,
            )
        db.commit()
        return result

    def recovery_action(self, db, case_id, app_id, event_id, action, evidence_note=None):
        app = self._application(db, case_id, app_id, lock=True)
        event = self._current_event(db, app_id, event_id)
        if event.recovery_status not in {"RECOVERY_REQUIRED", "RECOVERY_IN_PROGRESS"}:
            raise ValueError("Recovery action is not currently permitted.")
        if action not in RECOVERY_ACTIONS:
            raise ValueError("Unsupported recovery action.")
        resolving = action == "RESOLVE_REJECTION"
        if resolving and not (evidence_note or "").strip():
            raise ValueError("Record the evidence that confirms the issue was corrected.")
        db.add(RecoveryActionRecord(
            rejection_event_id=event.id, application_id=app_id, action=action,
            status="COMPLETED" if resolving else "REQUESTED",
            metadata_json={"evidence_note": evidence_note.strip()} if resolving else {},
        ))
        status = "RECOVERY_COMPLETED" if resolving else "RECOVERY_IN_PROGRESS"
        event.recovery_status = app.status = status
        EventRepository.record_application_event(
            db, app_id, "RECOVERY_RESOLVED" if resolving else "RECOVERY_ACTION_REQUESTED",
            {"rejection_event_id": event.id, "action": action}, commit=False,
        )
        db.commit()
        return self.state(db, case_id, app_id)

    def state(self, db, case_id, app_id):
        app = self._application(db, case_id, app_id)
        event = self._latest_event(db, app_id)
        recovery = event.recovery_status if event else "NONE"
        categories = []
        if event and event.evidence_id:
            decoded = db.query(RejectionDecode).filter_by(evidence_id=event.evidence_id, is_current=True).first()
            if decoded:
                categories = decoded.categories.get("items", [])
        actions = RECOVERY_ACTIONS if recovery in {"RECOVERY_REQUIRED", "RECOVERY_IN_PROGRESS"} else ()
        next_action = {
            "REJECTION_EVIDENCE_REQUIRED": "REQUEST_REJECTION_EVIDENCE",
            "REJECTION_EVIDENCE_RECEIVED": "DECODE_REJECTION",
            "RECOVERY_REQUIRED": "REQUEST_RECOVERY_DOCUMENT",
            "HUMAN_VERIFICATION_REQUIRED": "ESCALATE_HUMAN",
        }.get(recovery)
        return RecoveryStateResponse(
            application_id=app_id, status=app.status, recovery_status=recovery,
            event_id=event.id if event else None, rejection_categories=categories,
            next_action=next_action, available_actions=list(actions),
            human_verification_required=recovery == "HUMAN_VERIFICATION_REQUIRED",
        )

    @staticmethod
    def _decode_model(row):
        return RejectionDecodeResult(
            evidence_id=row.evidence_id, status=row.status, categories=row.categories.get("items", []),
            matched_codes=row.matched_codes.get("items", []), matched_signals=row.matched_signals.get("items", []),
            requires_human_verification=row.status != "SUPPORTED",
        )
