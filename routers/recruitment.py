# Recruitment and ATS routes for jobs, applicants, and interview scheduling
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
from models import User, Job, Applicant, Interview
from schemas import JobCreate, JobUpdate, JobResponse, ApplicantCreate, ApplicantUpdate, ApplicantResponse, InterviewCreate, InterviewUpdate, InterviewResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/recruitment", tags=["Recruitment"])


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(status: Optional[str] = None, department_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Job)
    if status:
        query = query.filter(Job.status == status)
    if department_id:
        query = query.filter(Job.department_id == department_id)
    return query.order_by(Job.created_at.desc()).all()


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    job = Job(**payload.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return job


@router.put("/jobs/{job_id}", response_model=JobResponse)
def update_job(job_id: int, payload: JobUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(job, field, value)
    db.commit()
    db.refresh(job)
    return job


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    db.delete(job)
    db.commit()


@router.get("/applicants", response_model=list[ApplicantResponse])
def list_applicants(job_id: Optional[int] = None, status: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    query = db.query(Applicant)
    if job_id:
        query = query.filter(Applicant.job_id == job_id)
    if status:
        query = query.filter(Applicant.status == status)
    return query.order_by(Applicant.created_at.desc()).all()


@router.post("/applicants", response_model=ApplicantResponse, status_code=status.HTTP_201_CREATED)
def create_applicant(payload: ApplicantCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    job = db.query(Job).filter(Job.id == payload.job_id, Job.status == "open").first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found or not open")
    applicant = Applicant(**payload.model_dump())
    db.add(applicant)
    db.commit()
    db.refresh(applicant)
    return applicant


@router.get("/applicants/{applicant_id}", response_model=ApplicantResponse)
def get_applicant(applicant_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant not found")
    return applicant


@router.put("/applicants/{applicant_id}", response_model=ApplicantResponse)
def update_applicant(applicant_id: int, payload: ApplicantUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(applicant, field, value)
    db.commit()
    db.refresh(applicant)
    return applicant


@router.delete("/applicants/{applicant_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_applicant(applicant_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant not found")
    db.delete(applicant)
    db.commit()


@router.put("/applicants/{applicant_id}/status", response_model=ApplicantResponse)
def update_applicant_status(applicant_id: int, new_status: str, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    valid_statuses = ["applied", "screening", "interview", "offer", "hired", "rejected"]
    if new_status not in valid_statuses:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid status. Choose from: {valid_statuses}")
    applicant = db.query(Applicant).filter(Applicant.id == applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant not found")
    applicant.status = new_status
    db.commit()
    db.refresh(applicant)
    return applicant


@router.get("/interviews", response_model=list[InterviewResponse])
def list_interviews(applicant_id: Optional[int] = None, interviewer_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Interview)
    if applicant_id:
        query = query.filter(Interview.applicant_id == applicant_id)
    if interviewer_id:
        query = query.filter(Interview.interviewer_id == interviewer_id)
    return query.order_by(Interview.scheduled_at.asc()).all()


@router.post("/interviews", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
def create_interview(payload: InterviewCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    applicant = db.query(Applicant).filter(Applicant.id == payload.applicant_id).first()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Applicant not found")
    interview = Interview(**payload.model_dump())
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


@router.get("/interviews/{interview_id}", response_model=InterviewResponse)
def get_interview(interview_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    return interview


@router.put("/interviews/{interview_id}", response_model=InterviewResponse)
def update_interview(interview_id: int, payload: InterviewUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(interview, field, value)
    db.commit()
    db.refresh(interview)
    return interview


@router.delete("/interviews/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interview(interview_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found")
    db.delete(interview)
    db.commit()
