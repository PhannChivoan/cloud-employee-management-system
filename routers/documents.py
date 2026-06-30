# Document management routes with file upload and digital signature requests
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, Document, SignatureRequest
from schemas import DocumentCreate, DocumentUpdate, DocumentResponse, SignatureRequestCreate, SignatureRequestResponse
from dependencies import get_current_user, require_hr_or_admin
import os, shutil, uuid

router = APIRouter(prefix="/documents", tags=["Documents"])
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")


@router.get("/", response_model=list[DocumentResponse])
def list_documents(employee_id: Optional[int] = None, document_type: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Document)
    if employee_id:
        query = query.filter(Document.employee_id == employee_id)
    if document_type:
        query = query.filter(Document.document_type == document_type)
    return query.order_by(Document.created_at.desc()).all()


@router.post("/", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_document(payload: DocumentCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    document = Document(**payload.model_dump())
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.post("/upload")
def upload_document(employee_id: int, document_type: str, name: str, uploaded_by: int, file: UploadFile = File(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    os.makedirs(f"{UPLOAD_DIR}/documents", exist_ok=True)
    ext = file.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    path = f"{UPLOAD_DIR}/documents/{filename}"
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    document = Document(employee_id=employee_id, name=name, document_type=document_type, file_url=path, uploaded_by=uploaded_by)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


@router.put("/{document_id}", response_model=DocumentResponse)
def update_document(document_id: int, payload: DocumentUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(document, field, value)
    db.commit()
    db.refresh(document)
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if document.file_url and os.path.exists(document.file_url):
        os.remove(document.file_url)
    db.delete(document)
    db.commit()


@router.get("/signature-requests/", response_model=list[SignatureRequestResponse])
def list_signature_requests(document_id: Optional[int] = None, requested_from: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(SignatureRequest)
    if document_id:
        query = query.filter(SignatureRequest.document_id == document_id)
    if requested_from:
        query = query.filter(SignatureRequest.requested_from == requested_from)
    return query.all()


@router.post("/signature-requests/", response_model=SignatureRequestResponse, status_code=status.HTTP_201_CREATED)
def create_signature_request(payload: SignatureRequestCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    document = db.query(Document).filter(Document.id == payload.document_id).first()
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    sig_request = SignatureRequest(**payload.model_dump())
    db.add(sig_request)
    db.commit()
    db.refresh(sig_request)
    return sig_request


@router.put("/signature-requests/{request_id}/sign", response_model=SignatureRequestResponse)
def sign_document(request_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sig_request = db.query(SignatureRequest).filter(SignatureRequest.id == request_id).first()
    if not sig_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signature request not found")
    if sig_request.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Signature request already processed")
    sig_request.status = "signed"
    sig_request.signed_at = datetime.utcnow()
    db.commit()
    db.refresh(sig_request)
    return sig_request


@router.put("/signature-requests/{request_id}/reject", response_model=SignatureRequestResponse)
def reject_signature(request_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sig_request = db.query(SignatureRequest).filter(SignatureRequest.id == request_id).first()
    if not sig_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signature request not found")
    sig_request.status = "rejected"
    db.commit()
    db.refresh(sig_request)
    return sig_request
