"""
Yojana Saathi - Document & Readiness Coordinator
================================================
Central orchestration service for Phase 5:
- File upload, validation, deduplication
- Text and structured field extraction
- Deterministic profile/document comparison
- Discrepancy lifecycle & human resolution
- Application-specific readiness calculation
- Multi-application state isolation & explicit document sharing
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from backend.app.agent.state import AgentState
from backend.app.db.models.document import Document
from backend.app.db.models.document_discrepancy import DocumentDiscrepancy
from backend.app.db.repositories.document_repository import (
    ApplicationRequirementRepository,
    DocumentDiscrepancyRepository,
    DocumentRepository,
)
from backend.app.db.repositories.event_repository import EventRepository
from backend.app.db.repositories.application_repository import ApplicationRepository
from backend.app.integrations.storage import StorageAdapter
from backend.app.db.repositories.case_repository import CaseRepository
from backend.app.db.repositories.confirmation_repository import ConfirmationRepository
from backend.app.db.services.profile_persistence import apply_reviewed_patch
from backend.app.profile.confirmation import ConfirmationManager
from backend.app.profile.patcher import ProfilePatcher
from backend.app.schemas.document import (
    ApplicationDocumentChecklistItem,
    ApplicationReadiness,
    DiscrepancyStatus,
    DocumentDiscrepancyItem,
    DocumentExtractionResult,
    DocumentItemResponse,
    DocumentRequirementStatus,
    DocumentUploadResponse,
    ReadinessStatus,
)
from backend.app.services.discrepancy_engine import (
    DiscrepancyEngine, verification_fields_missing, verification_value,
)
from backend.app.services.document_processor import DocumentProcessor
from backend.app.services.document_requirements import (
    DOCUMENT_VERIFICATION_FIELDS_MAP,
    generate_application_checklist,
    get_scheme_document_requirements,
)
from backend.app.services.readiness_engine import ReadinessEngine


logger = logging.getLogger(__name__)


class DocumentCoordinator:
    """Coordinates document lifecycle, extraction, verification, and application readiness."""

    def __init__(self, storage_adapter: Optional[StorageAdapter] = None):
        self.storage = storage_adapter or StorageAdapter()

    @staticmethod
    def _get_app_docs_from_state(state: AgentState, application_id: str) -> List[Dict[str, Any]]:
        docs = getattr(state, "documents", [])
        if isinstance(docs, dict):
            return docs.get(application_id, [])
        elif isinstance(docs, list):
            return [d for d in docs if isinstance(d, dict) and d.get("application_id") == application_id]
        return []

    @staticmethod
    def _add_doc_to_state(state: AgentState, application_id: str, doc_dict: Dict[str, Any]) -> None:
        if not hasattr(state, "documents") or state.documents is None:
            state.documents = []
        if isinstance(state.documents, list):
            state.documents.append(doc_dict)
        elif isinstance(state.documents, dict):
            if application_id not in state.documents:
                state.documents[application_id] = []
            state.documents[application_id].append(doc_dict)

    @staticmethod
    def _find_doc_in_state(state: AgentState, document_id: str) -> Optional[Dict[str, Any]]:
        docs = getattr(state, "documents", [])
        if isinstance(docs, list):
            return next((d for d in docs if isinstance(d, dict) and d.get("id") == document_id), None)
        elif isinstance(docs, dict):
            for d_list in docs.values():
                for d in d_list:
                    if isinstance(d, dict) and d.get("id") == document_id:
                        return d
        return None

    @staticmethod
    def _find_discrepancy_in_state(state: AgentState, discrepancy_id: str) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        docs = getattr(state, "documents", [])
        all_docs = []
        if isinstance(docs, list):
            all_docs = docs
        elif isinstance(docs, dict):
            for d_list in docs.values():
                all_docs.extend(d_list)

        for d in all_docs:
            if isinstance(d, dict):
                for disc in d.get("discrepancies", []):
                    d_id = disc.get("id") or disc.get("discrepancy_id")
                    if d_id == discrepancy_id:
                        return disc, d
        return None, None

    @staticmethod
    def _case_application(db: Session, state: AgentState, application_id: str):
        application = ApplicationRepository.get_application(db, application_id)
        if not application or application.case_id != state.case_id:
            raise ValueError("Application not found in this case.")
        return application

    def _requirement_for_type(self, state, application_id, document_type, requirement_id, db):
        checklist = self.get_application_checklist(state, application_id, db)
        match = next((item for item in checklist if item.document_type == document_type), None)
        if requirement_id and (not match or match.requirement_id != requirement_id):
            raise ValueError("The selected requirement does not match the document type for this application.")
        return match.requirement_id if match else None

    def get_application_checklist(
        self,
        state: AgentState,
        application_id: str,
        db: Optional[Session] = None,
    ) -> List[ApplicationDocumentChecklistItem]:
        """Returns the document checklist for a specific application."""
        scheme_id = None
        # Find scheme_id for application
        if application_id in state.applications:
            # state.applications could be keyed by scheme_id or application_id
            scheme_id = state.applications[application_id].get("scheme_id")
        if not scheme_id:
            for s_id, app_info in state.applications.items():
                if app_info.get("id") == application_id:
                    scheme_id = s_id
                    break

        if db:
            scheme_id = self._case_application(db, state, application_id).scheme_id

        if not scheme_id:
            scheme_id = state.active_scheme_id or "unknown_scheme"

        # Fetch linked documents
        linked_docs: List[Any] = []
        if db:
            linked_docs = DocumentRepository.list_by_application(db, application_id)
        else:
            # In-memory documents from state
            app_docs = state.documents if hasattr(state, "documents") else []
            if isinstance(app_docs, dict):
                linked_docs = app_docs.get(application_id, [])
            elif isinstance(app_docs, list):
                linked_docs = [d for d in app_docs if isinstance(d, dict) and d.get("application_id") == application_id]


        return generate_application_checklist(application_id, scheme_id, linked_docs, db, profile=state.profile)

    def upload_document(
        self,
        state: AgentState,
        application_id: str,
        document_type: str,
        filename: str,
        file_bytes: bytes,
        mime_type: Optional[str] = None,
        requirement_id: Optional[str] = None,
        db: Optional[Session] = None,
    ) -> DocumentUploadResponse:
        """
        Validates, stores, deduplicates, and registers an uploaded document for an application.
        """
        requirement_id = self._requirement_for_type(state, application_id, document_type, requirement_id, db)

        # 1. Validate file
        is_valid, err_msg, detected_mime = self.storage.validate_file_upload(
            filename=filename, content=file_bytes, mime_type=mime_type
        )
        if not is_valid:
            raise ValueError(f"File validation failed: {err_msg}")

        # 2. Content hash & deduplication check
        sha256_hash = self.storage.compute_sha256(file_bytes)

        if db:
            existing = DocumentRepository.find_by_hash(db, application_id, sha256_hash, document_type)
            if existing:
                return DocumentUploadResponse(
                    document_id=existing.id,
                    application_id=existing.application_id,
                    requirement_id=existing.requirement_id,
                    document_type=existing.document_type,
                    status=existing.status,
                    processing_status=existing.extraction_status or "PENDING",
                    original_filename=existing.original_filename,
                    mime_type=existing.mime_type,
                    size_bytes=existing.size_bytes,
                    sha256=existing.sha256_hash,
                    uploaded_at=existing.created_at.isoformat(),
                )
        else:
            app_docs = self._get_app_docs_from_state(state, application_id)
            existing = next((
                d for d in app_docs if d.get("sha256_hash") == sha256_hash and d.get("document_type") == document_type
            ), None)
            if existing:
                return DocumentUploadResponse(
                    document_id=existing["id"],
                    application_id=existing.get("application_id", application_id),
                    requirement_id=existing.get("requirement_id"),
                    document_type=existing["document_type"],
                    status=existing["status"],
                    processing_status=existing.get("extraction_status") or "PENDING",
                    original_filename=existing.get("original_filename"),
                    mime_type=existing.get("mime_type"),
                    size_bytes=existing.get("size_bytes"),
                    sha256=existing.get("sha256_hash"),
                    uploaded_at=existing.get("created_at") or datetime.utcnow().isoformat(),
                )

        # 3. Save physical file to storage
        storage_ref = self.storage.save_file(
            filename=filename, content=file_bytes, subfolder=application_id
        )

        # 5. Persist document record
        if db:
            doc_record = DocumentRepository.create_document(
                db=db,
                application_id=application_id,
                document_type=document_type,
                file_reference=storage_ref,
                requirement_id=requirement_id,
                original_filename=filename,
                mime_type=detected_mime,
                size_bytes=len(file_bytes),
                sha256_hash=sha256_hash,
                status="UPLOADED",
                extraction_status="PENDING",
                verification_status="PENDING",
            )
            # Update application requirement link if requirement_id exists
            if requirement_id:
                ApplicationRequirementRepository.get_or_create_requirement(
                    db=db,
                    application_id=application_id,
                    requirement_id=requirement_id,
                    document_type=document_type,
                    status="UPLOADED",
                    document_id=doc_record.id,
                )
            # Record audit event
            EventRepository.record_application_event(
                db=db,
                application_id=application_id,
                event_type="DOCUMENT_UPLOADED",
                event_data={
                    "document_id": doc_record.id,
                    "document_type": document_type,
                    "filename": filename,
                    "sha256": sha256_hash,
                },
            )
            db.commit()
            db.refresh(doc_record)

            doc_id = doc_record.id
            uploaded_at = doc_record.created_at.isoformat()
            status = doc_record.status
        else:
            # In-memory tracking
            import uuid
            doc_id = f"doc_{uuid.uuid4().hex[:12]}"
            uploaded_at = datetime.utcnow().isoformat()
            status = "UPLOADED"

            mock_doc = {
                "id": doc_id,
                "application_id": application_id,
                "document_type": document_type,
                "requirement_id": requirement_id,
                "file_reference": storage_ref,
                "original_filename": filename,
                "mime_type": detected_mime,
                "size_bytes": len(file_bytes),
                "sha256_hash": sha256_hash,
                "status": status,
                "extraction_status": "PENDING",
                "verification_status": "PENDING",
                "extracted_data": None,
                "discrepancies": [],
                "created_at": uploaded_at,
            }
            self._add_doc_to_state(state, application_id, mock_doc)

        return DocumentUploadResponse(
            document_id=doc_id,
            application_id=application_id,
            requirement_id=requirement_id,
            document_type=document_type,
            status=status,
            processing_status="PENDING",
            original_filename=filename,
            mime_type=detected_mime,
            size_bytes=len(file_bytes),
            sha256=sha256_hash,
            uploaded_at=uploaded_at,
        )

    def process_and_verify_document(
        self,
        state: AgentState,
        document_id: str,
        application_id: str,
        db: Optional[Session] = None,
    ) -> DocumentItemResponse:
        """
        Processes an uploaded document:
        1. Reads file bytes from storage
        2. Extracts raw text and structured fields via DocumentProcessor
        3. Compares structured facts against confirmed CitizenProfile
        4. Detects discrepancies without auto-rejecting
        5. Updates document and requirement status
        """
        doc = None
        file_ref = None
        doc_type = None
        mime = None
        orig_name = None
        req_id = None

        if db:
            doc = DocumentRepository.get_document(db, document_id)
            if not doc or doc.application_id != application_id:
                raise ValueError("Document not found in this application.")
            self._case_application(db, state, application_id)
            file_ref = doc.file_reference
            doc_type = doc.document_type
            mime = doc.mime_type
            orig_name = doc.original_filename
            req_id = doc.requirement_id
        else:
            doc = self._find_doc_in_state(state, document_id)
            if not doc or doc.get("application_id") != application_id:
                raise ValueError("Document not found in this application.")
            file_ref = doc.get("file_reference")
            doc_type = doc.get("document_type")
            mime = doc.get("mime_type")
            orig_name = doc.get("original_filename")
            req_id = doc.get("requirement_id")

        if not file_ref:
            raise ValueError(f"Document '{document_id}' has no valid file reference.")

        # 1. Fetch file bytes
        file_bytes = self.storage.get_file_bytes(file_ref)
        if not file_bytes:
            raise ValueError(f"Could not read document file from storage reference: {file_ref}")

        # Check duplicate OCR processing avoidance:
        # If this document itself or another document record with identical content hash already extracted data successfully:
        sha256_hash = getattr(doc, "sha256_hash", None) if db else (doc.get("sha256_hash") if isinstance(doc, dict) else None)
        reused_extraction = None

        existing_status = getattr(doc, "extraction_status", None) if db else (doc.get("extraction_status") if isinstance(doc, dict) else None)
        existing_data = getattr(doc, "extracted_data", None) if db else (doc.get("extracted_data") if isinstance(doc, dict) else None)

        if existing_status == "SUCCESS" and existing_data:
            reused_extraction = DocumentExtractionResult(
                document_type=doc_type,
                fields=existing_data,
                extraction_status="SUCCESS",
                raw_text="",
                extraction_method="REUSED_CACHE",
                ocr_provider="tesseract",
                pages_processed=1,
            )
        elif sha256_hash:
            if db:
                prev_doc = DocumentRepository.find_processed_by_hash(db, state.case_id, sha256_hash, doc_type)
                if prev_doc and prev_doc.id != document_id and prev_doc.extracted_data:
                    reused_extraction = DocumentExtractionResult(
                        document_type=doc_type,
                        fields=prev_doc.extracted_data,
                        extraction_status=prev_doc.extraction_status or "SUCCESS",
                        raw_text="",
                        extraction_method="REUSED_CACHE",
                        ocr_provider="tesseract",
                        pages_processed=1,
                    )
            else:
                for app_d in getattr(state, "documents", []):
                    if (
                        isinstance(app_d, dict)
                        and app_d.get("id") != document_id
                        and app_d.get("sha256_hash") == sha256_hash
                        and app_d.get("document_type") == doc_type
                        and app_d.get("extraction_status") == "SUCCESS"
                        and app_d.get("extracted_data")
                    ):
                        reused_extraction = DocumentExtractionResult(
                            document_type=doc_type,
                            fields=app_d.get("extracted_data"),
                            extraction_status="SUCCESS",
                            raw_text="",
                            extraction_method="REUSED_CACHE",
                            ocr_provider="tesseract",
                            pages_processed=1,
                        )
                        break

        if reused_extraction:
            extraction = reused_extraction
        else:
            # 2. Extract structured fields via native PDF or OCR
            extraction = DocumentProcessor.process_file(
                file_bytes=file_bytes,
                mime_type=mime or "application/pdf",
                filename=orig_name or "document",
                document_type=doc_type,
            )

        # 3. Compare with confirmed profile
        profile_data = state.profile or {}
        v_fields = DOCUMENT_VERIFICATION_FIELDS_MAP.get(doc_type, ["name"])

        discrepancies: List[DocumentDiscrepancyItem] = []
        if extraction.extraction_status == "SUCCESS":
            discrepancies = DiscrepancyEngine.compare_document_with_profile(
                document_id=document_id,
                application_id=application_id,
                extracted_data=extraction.fields,
                profile_data=profile_data,
                verification_fields=v_fields,
            )

        # 4. Determine resulting statuses
        if extraction.extraction_status != "SUCCESS":
            doc_status = "INVALID"
            v_status = "NOT_VERIFIED"
            req_status = DocumentRequirementStatus.INVALID.value
        elif discrepancies:
            doc_status = "MISMATCH"
            v_status = "MISMATCH"
            req_status = DocumentRequirementStatus.MISMATCH.value
        elif verification_fields_missing(v_fields, profile_data, extraction.fields):
            doc_status = "NEEDS_REVIEW"
            v_status = "NOT_VERIFIED"
            req_status = DocumentRequirementStatus.UPLOADED.value
        else:
            doc_status = "VERIFIED"
            v_status = "VERIFIED"
            req_status = DocumentRequirementStatus.VERIFIED.value

        # 5. Persist updates
        if db:
            DocumentRepository.update_document(
                db=db,
                document_id=document_id,
                status=doc_status,
                extraction_status=extraction.extraction_status,
                verification_status=v_status,
                extracted_data=extraction.fields,
            )
            if req_id:
                ApplicationRequirementRepository.update_requirement(
                    db=db,
                    application_id=application_id,
                    requirement_id=req_id,
                    status=req_status,
                    document_id=document_id,
                )
            previous = DocumentDiscrepancyRepository.list_by_document(db, document_id)
            for disc in discrepancies:
                same_review = next((
                    saved for saved in previous
                    if saved.status == "OPEN" and saved.field_name == disc.field_name
                    and saved.profile_value == disc.profile_value and saved.document_value == disc.document_value
                ), None)
                if not same_review:
                    DocumentDiscrepancyRepository.create_discrepancy(
                        db=db, document_id=document_id, application_id=application_id,
                        field_name=disc.field_name, profile_value=disc.profile_value,
                        document_value=disc.document_value, discrepancy_type=disc.discrepancy_type,
                        status=disc.status,
                    )
            for saved in previous:
                if saved.status in {"OPEN", "ESCALATED"} and not any(
                    disc.field_name == saved.field_name and disc.profile_value == saved.profile_value
                    and disc.document_value == saved.document_value for disc in discrepancies
                ):
                    DocumentDiscrepancyRepository.resolve_discrepancy(db, saved.id, "SUPERSEDED")

            # Record events
            EventRepository.record_application_event(
                db=db,
                application_id=application_id,
                event_type="DOCUMENT_PROCESSED",
                event_data={
                    "document_id": document_id,
                    "extraction_status": extraction.extraction_status,
                    "verification_status": v_status,
                    "discrepancies_count": len(discrepancies),
                    "extraction_method": extraction.extraction_method,
                    "ocr_provider": extraction.ocr_provider,
                },
            )
            db.commit()
        else:
            doc["status"] = doc_status
            doc["extraction_status"] = extraction.extraction_status
            doc["verification_status"] = v_status
            doc["extracted_data"] = extraction.fields
            doc["discrepancies"] = [d.model_dump() if hasattr(d, "model_dump") else d.dict() for d in discrepancies]
            doc["extraction_method"] = extraction.extraction_method
            doc["ocr_provider"] = extraction.ocr_provider
            doc["pages_processed"] = extraction.pages_processed

        return DocumentItemResponse(
            document_id=document_id,
            application_id=application_id,
            requirement_id=req_id,
            document_type=doc_type,
            status=doc_status,
            original_filename=orig_name,
            mime_type=mime,
            extracted_data=extraction.fields,
            extraction_status=extraction.extraction_status,
            verification_status=v_status,
            discrepancies=discrepancies,
            extraction_method=extraction.extraction_method,
            ocr_provider=extraction.ocr_provider,
            pages_processed=extraction.pages_processed,
        )

    def resolve_discrepancy(
        self,
        state: AgentState,
        discrepancy_id: str,
        resolution: str,  # KEEP_PROFILE, USE_DOCUMENT, ESCALATE
        db: Optional[Session] = None,
    ) -> Dict[str, Any]:
        """
        Resolves a factual discrepancy without auto-rejecting.
        - KEEP_PROFILE: User confirms profile fact; document discrepancy resolved.
        - USE_DOCUMENT: User accepts document value as new profile truth. Invokes
          Phase 3 confirmation mechanism to update confirmed profile, invalidates stale
          scheme evaluations, and reevaluates affected schemes.
        - ESCALATE: Escalated for CSC supervisor review.
        """
        statuses = {
            "KEEP_PROFILE": DiscrepancyStatus.USER_CONFIRMED_PROFILE.value,
            "USE_DOCUMENT": DiscrepancyStatus.USER_CONFIRMED_DOCUMENT.value,
            "ESCALATE": DiscrepancyStatus.ESCALATED.value,
        }
        if resolution not in statuses:
            raise ValueError(f"Unsupported resolution type '{resolution}'.")
        result_status = statuses[resolution]
        if db:
            CaseRepository.lock_case(db, state.case_id)
            discrepancy = DocumentDiscrepancyRepository.get_discrepancy(db, discrepancy_id)
            if not discrepancy or discrepancy.status != "OPEN":
                raise ValueError("This discrepancy is no longer open.")
            document = DocumentRepository.get_document(db, discrepancy.document_id)
            if not document or document.application_id != discrepancy.application_id:
                raise ValueError("Discrepancy not found in this application.")
            self._case_application(db, state, document.application_id)
            field_name, doc_val = discrepancy.field_name, discrepancy.document_value
            if (verification_value(state.profile, field_name) != discrepancy.profile_value
                    or verification_value(document.extracted_data or {}, field_name) != doc_val):
                raise ValueError("The profile or document changed. Reprocess the document before resolving the discrepancy.")
        else:
            discrepancy, document = self._find_discrepancy_in_state(state, discrepancy_id)
            if not discrepancy or not document or discrepancy["status"] != "OPEN":
                raise ValueError("This discrepancy is no longer open.")
            field_name, doc_val = discrepancy["field_name"], discrepancy["document_value"]

        profile_updated = resolution == "USE_DOCUMENT"
        if profile_updated:
            changes = {field_name: doc_val}
            if field_name in {"land_acres", "land_holding_acres"}:
                changes.update(land_acres=doc_val, land_holding_acres=doc_val)
            patch = ProfilePatcher.create_patch(changes)
            if field_name not in patch.changes:
                raise ValueError("The document value cannot be used as a confirmed profile fact.")
            confirmation = ConfirmationManager.create_pending_confirmation(state.profile, patch)
            if db:
                ConfirmationRepository.supersede_pending(db, state.case_id)
                apply_reviewed_patch(db, state, confirmation)
                EventRepository.record_agent_event(
                    db=db, case_id=state.case_id, iteration=state.iteration, stage=state.stage,
                    action="CONFIRM_PROFILE", reason_code="DOCUMENT_VALUE_CONFIRMED",
                    state_fingerprint=state.get_fingerprint(),
                    event_data={"discrepancy_id": discrepancy_id, "confirmed_fields": [field_name]},
                    commit=False,
                )
            else:
                ConfirmationManager.apply_confirmation(confirmation, state)
                state.invalidate_eligibility_if_stale()

        if db:
            DocumentDiscrepancyRepository.resolve_discrepancy(db, discrepancy_id, result_status)
            saved = DocumentDiscrepancyRepository.list_by_document(db, document.id)
            remaining = any(d.status in {"OPEN", "ESCALATED"} for d in saved)
            if not remaining:
                missing = verification_fields_missing(
                    DOCUMENT_VERIFICATION_FIELDS_MAP.get(document.document_type, ["name"]),
                    state.profile, document.extracted_data or {},
                )
                verification = "NOT_VERIFIED" if missing else "VERIFIED"
                document_status = "NEEDS_REVIEW" if missing else "VERIFIED"
                DocumentRepository.update_document(db, document.id, status=document_status, verification_status=verification)
                if document.requirement_id:
                    ApplicationRequirementRepository.update_requirement(
                        db, document.application_id, document.requirement_id,
                        status="UPLOADED" if missing else "VERIFIED", document_id=document.id,
                    )
            db.commit()
        else:
            discrepancy["status"] = result_status
            if not any(d["status"] in {"OPEN", "ESCALATED"} for d in document.get("discrepancies", [])):
                missing = verification_fields_missing(
                    DOCUMENT_VERIFICATION_FIELDS_MAP.get(document.get("document_type"), ["name"]),
                    state.profile, document.get("extracted_data") or {},
                )
                document["verification_status"] = "NOT_VERIFIED" if missing else "VERIFIED"
                document["status"] = "NEEDS_REVIEW" if missing else "VERIFIED"

        return {
            "discrepancy_id": discrepancy_id,
            "field_name": field_name,
            "resolution": resolution,
            "status": result_status,
            "profile_updated": profile_updated,
        }

    def link_document_to_application(
        self,
        state: AgentState,
        source_document_id: str,
        target_application_id: str,
        requirement_id: Optional[str] = None,
        db: Optional[Session] = None,
    ) -> Dict[str, Any]:
        """
        Explicitly links an already-verified document to another application track
        (document sharing across applications). Application A remains untouched.
        """
        if db:
            src_doc = DocumentRepository.get_document(db, source_document_id)
            if not src_doc:
                raise ValueError(f"Source document '{source_document_id}' not found.")
            self._case_application(db, state, src_doc.application_id)
            self._case_application(db, state, target_application_id)
            if src_doc.application_id == target_application_id:
                raise ValueError("Select a different application for the shared document.")

            doc_type = src_doc.document_type
            requirement_id = self._requirement_for_type(state, target_application_id, doc_type, requirement_id, db)
            existing = DocumentRepository.find_by_hash(db, target_application_id, src_doc.sha256_hash, doc_type)
            if src_doc.sha256_hash and existing:
                return {
                    "status": "LINKED", "source_document_id": source_document_id,
                    "target_application_id": target_application_id, "shared_document_id": existing.id,
                }
            # Create a shared document reference for target application
            shared_doc = DocumentRepository.create_document(
                db=db,
                application_id=target_application_id,
                document_type=doc_type,
                file_reference=src_doc.file_reference,
                requirement_id=requirement_id,
                original_filename=src_doc.original_filename,
                mime_type=src_doc.mime_type,
                size_bytes=src_doc.size_bytes,
                sha256_hash=src_doc.sha256_hash,
                status=src_doc.status,
                extraction_status=src_doc.extraction_status,
                verification_status=src_doc.verification_status,
                extracted_data=src_doc.extracted_data,
            )
            if requirement_id:
                ApplicationRequirementRepository.get_or_create_requirement(
                    db, target_application_id, requirement_id, doc_type, document_id=shared_doc.id,
                )
                ApplicationRequirementRepository.update_requirement(
                    db, target_application_id, requirement_id, status=shared_doc.status, document_id=shared_doc.id,
                )
            db.commit()
            return {
                "status": "LINKED",
                "source_document_id": source_document_id,
                "target_application_id": target_application_id,
                "shared_document_id": shared_doc.id,
            }
        else:
            # In-memory linking
            src_doc = self._find_doc_in_state(state, source_document_id)
            if not src_doc:
                raise ValueError(f"Source document '{source_document_id}' not found in state.")

            import uuid
            shared_id = f"doc_shared_{uuid.uuid4().hex[:8]}"
            shared_doc = dict(src_doc)
            shared_doc["id"] = shared_id
            shared_doc["application_id"] = target_application_id
            if requirement_id:
                shared_doc["requirement_id"] = requirement_id

            self._add_doc_to_state(state, target_application_id, shared_doc)
            return {
                "status": "LINKED",
                "source_document_id": source_document_id,
                "target_application_id": target_application_id,
                "shared_document_id": shared_id,
            }

    def compute_readiness(
        self,
        state: AgentState,
        application_id: str,
        db: Optional[Session] = None,
        *,
        record_event: bool = True,
    ) -> ApplicationReadiness:
        """
        Computes deterministic readiness for an application track.
        """
        scheme_id = None
        for s_id, app_info in state.applications.items():
            if app_info.get("id") == application_id or s_id == application_id:
                scheme_id = s_id
                break

        if db:
            scheme_id = self._case_application(db, state, application_id).scheme_id

        if not scheme_id:
            scheme_id = state.active_scheme_id or "unknown_scheme"

        checklist = self.get_application_checklist(state, application_id, db)

        # Get open discrepancies
        discrepancies: List[DocumentDiscrepancyItem] = []
        if db:
            disc_records = DocumentDiscrepancyRepository.list_by_application(db, application_id)
            for d in disc_records:
                discrepancies.append(
                    DocumentDiscrepancyItem(
                        discrepancy_id=d.id,
                        document_id=d.document_id,
                        application_id=d.application_id,
                        field_name=d.field_name,
                        profile_value=d.profile_value,
                        document_value=d.document_value,
                        discrepancy_type=d.discrepancy_type,
                        status=d.status,
                        created_at=d.created_at.isoformat() if d.created_at else None,
                        resolved_at=d.resolved_at.isoformat() if d.resolved_at else None,
                    )
                )
        else:
            app_docs = self._get_app_docs_from_state(state, application_id)
            for d in app_docs:
                for disc in d.get("discrepancies", []):
                    discrepancies.append(DocumentDiscrepancyItem(**disc))

        readiness = ReadinessEngine.calculate_readiness(
            application_id=application_id,
            scheme_id=scheme_id,
            checklist=checklist,
            discrepancies=discrepancies,
        )

        if db and record_event:
            EventRepository.record_agent_event(
                db=db,
                case_id=state.case_id,
                iteration=state.iteration,
                stage=state.stage,
                action="CALCULATE_READINESS",
                reason_code="READINESS_RECALCULATED",
                state_fingerprint=state.get_fingerprint(),
                event_data={
                    "application_id": application_id,
                    "readiness_status": readiness.status,
                    "verified_requirements": readiness.verified_requirements,
                    "total_requirements": readiness.total_requirements,
                },
            )
            db.commit()

        return readiness
