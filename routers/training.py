# Training and development routes for courses, enrollments, and certifications
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, Course, TrainingEnrollment, Certification
from schemas import CourseCreate, CourseUpdate, CourseResponse, TrainingEnrollmentCreate, TrainingEnrollmentUpdate, TrainingEnrollmentResponse, CertificationCreate, CertificationUpdate, CertificationResponse
from dependencies import get_current_user, require_hr_or_admin
import os, shutil, uuid

router = APIRouter(prefix="/training", tags=["Training"])
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")


@router.get("/courses", response_model=list[CourseResponse])
def list_courses(category: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Course).filter(Course.is_active == True)
    if category:
        query = query.filter(Course.category == category)
    return query.all()


@router.post("/courses", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/courses/{course_id}", response_model=CourseResponse)
def get_course(course_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    return course


@router.put("/courses/{course_id}", response_model=CourseResponse)
def update_course(course_id: int, payload: CourseUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    return course


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
    db.delete(course)
    db.commit()


@router.get("/enrollments", response_model=list[TrainingEnrollmentResponse])
def list_enrollments(employee_id: Optional[int] = None, course_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(TrainingEnrollment)
    if employee_id:
        query = query.filter(TrainingEnrollment.employee_id == employee_id)
    if course_id:
        query = query.filter(TrainingEnrollment.course_id == course_id)
    return query.all()


@router.post("/enrollments", response_model=TrainingEnrollmentResponse, status_code=status.HTTP_201_CREATED)
def create_enrollment(payload: TrainingEnrollmentCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    existing = db.query(TrainingEnrollment).filter(TrainingEnrollment.employee_id == payload.employee_id, TrainingEnrollment.course_id == payload.course_id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee already enrolled in this course")
    enrollment = TrainingEnrollment(**payload.model_dump())
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/enrollments/{enrollment_id}", response_model=TrainingEnrollmentResponse)
def get_enrollment(enrollment_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    enrollment = db.query(TrainingEnrollment).filter(TrainingEnrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    return enrollment


@router.put("/enrollments/{enrollment_id}", response_model=TrainingEnrollmentResponse)
def update_enrollment(enrollment_id: int, payload: TrainingEnrollmentUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    enrollment = db.query(TrainingEnrollment).filter(TrainingEnrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    if payload.status == "completed" and not enrollment.completed_at:
        enrollment.completed_at = datetime.utcnow()
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(enrollment, field, value)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.delete("/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enrollment(enrollment_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    enrollment = db.query(TrainingEnrollment).filter(TrainingEnrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    db.delete(enrollment)
    db.commit()


@router.get("/certifications", response_model=list[CertificationResponse])
def list_certifications(employee_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Certification)
    if employee_id:
        query = query.filter(Certification.employee_id == employee_id)
    return query.all()


@router.post("/certifications", response_model=CertificationResponse, status_code=status.HTTP_201_CREATED)
def create_certification(payload: CertificationCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cert = Certification(**payload.model_dump())
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert


@router.post("/certifications/{cert_id}/upload")
def upload_certification_file(cert_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cert = db.query(Certification).filter(Certification.id == cert_id).first()
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found")
    os.makedirs(f"{UPLOAD_DIR}/certifications", exist_ok=True)
    ext = file.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    path = f"{UPLOAD_DIR}/certifications/{filename}"
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    cert.file_url = path
    db.commit()
    return {"file_url": path}


@router.get("/certifications/{cert_id}", response_model=CertificationResponse)
def get_certification(cert_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cert = db.query(Certification).filter(Certification.id == cert_id).first()
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found")
    return cert


@router.put("/certifications/{cert_id}", response_model=CertificationResponse)
def update_certification(cert_id: int, payload: CertificationUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cert = db.query(Certification).filter(Certification.id == cert_id).first()
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(cert, field, value)
    db.commit()
    db.refresh(cert)
    return cert


@router.delete("/certifications/{cert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_certification(cert_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    cert = db.query(Certification).filter(Certification.id == cert_id).first()
    if not cert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certification not found")
    db.delete(cert)
    db.commit()
