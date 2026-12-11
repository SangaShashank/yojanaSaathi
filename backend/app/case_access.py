"""Case-scoped credentials for citizens and the operators they authorize."""

import hashlib
import secrets
from typing import Literal

from fastapi import Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.db.repositories.application_repository import ApplicationRepository
from backend.app.db.repositories.case_repository import CaseRepository
from backend.app.db.repositories.document_repository import DocumentRepository
from backend.app.db.session import get_db


CaseRole = Literal["owner", "operator"]
ACCESS_COOKIE = "yojana_case_access"
bearer = HTTPBearer(auto_error=False)


def new_case_key() -> str:
    return secrets.token_urlsafe(32)


def key_digest(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def check_case_key(db: Session, case_id: str, key: str) -> CaseRole:
    case = CaseRepository.get_case(db, case_id)
    if not case or not 1 <= len(key) <= 128:
        raise HTTPException(status_code=403, detail="Case access denied.")
    digest = key_digest(key)
    if case.owner_access_digest and secrets.compare_digest(case.owner_access_digest, digest):
        return "owner"
    if case.operator_access_digest and secrets.compare_digest(case.operator_access_digest, digest):
        return "operator"
    raise HTTPException(status_code=403, detail="Case access denied.")


def set_case_cookie(request: Request, response: Response, case_id: str, key: str) -> None:
    response.set_cookie(
        ACCESS_COOKIE, key, path=f"/api/cases/{case_id}", httponly=True,
        secure=request.url.scheme == "https", samesite="strict", max_age=30 * 24 * 60 * 60,
    )
    response.headers["Cache-Control"] = "no-store"


def require_case_access(
    case_id: str, request: Request, response: Response,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> CaseRole:
    key = credentials.credentials if credentials else request.cookies.get(ACCESS_COOKIE)
    if not key:
        raise HTTPException(status_code=401, detail="A case access key is required.")
    if not credentials and request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and origin != f"{request.url.scheme}://{request.url.netloc}":
            raise HTTPException(status_code=403, detail="Cross-origin case update denied.")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        CaseRepository.lock_case(db, case_id)
    response.headers["Cache-Control"] = "no-store"
    return check_case_key(db, case_id, key)


def require_application(case_id: str, application_id: str, db: Session = Depends(get_db)):
    application = ApplicationRepository.get_application(db, application_id)
    if not application or application.case_id != case_id:
        raise HTTPException(status_code=404, detail="Application not found in this case.")
    return application


def require_document(application_id: str, document_id: str, db: Session = Depends(get_db)):
    document = DocumentRepository.get_document(db, document_id)
    if not document or document.application_id != application_id:
        raise HTTPException(status_code=404, detail="Document not found in this application.")
    return document
