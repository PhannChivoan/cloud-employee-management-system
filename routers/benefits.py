# Benefits administration routes for plans, enrollments, and claims
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, BenefitPlan, BenefitEnrollment, BenefitClaim
from schemas import BenefitPlanCreate, BenefitPlanUpdate, BenefitPlanResponse, BenefitEnrollmentCreate, BenefitEnrollmentResponse, BenefitClaimCreate, BenefitClaimUpdate, BenefitClaimResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/benefits", tags=["Benefits"])


@router.get("/plans", response_model=list[BenefitPlanResponse])
def list_plans(plan_type: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(BenefitPlan).filter(BenefitPlan.is_active == True)
    if plan_type:
        query = query.filter(BenefitPlan.plan_type == plan_type)
    return query.all()


@router.post("/plans", response_model=BenefitPlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(payload: BenefitPlanCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    plan = BenefitPlan(**payload.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/plans/{plan_id}", response_model=BenefitPlanResponse)
def get_plan(plan_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    plan = db.query(BenefitPlan).filter(BenefitPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Benefit plan not found")
    return plan


@router.put("/plans/{plan_id}", response_model=BenefitPlanResponse)
def update_plan(plan_id: int, payload: BenefitPlanUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    plan = db.query(BenefitPlan).filter(BenefitPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Benefit plan not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(plan, field, value)
    db.commit()
    db.refresh(plan)
    return plan


@router.delete("/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(plan_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    plan = db.query(BenefitPlan).filter(BenefitPlan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Benefit plan not found")
    db.delete(plan)
    db.commit()


@router.get("/enrollments", response_model=list[BenefitEnrollmentResponse])
def list_enrollments(employee_id: Optional[int] = None, plan_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(BenefitEnrollment)
    if employee_id:
        query = query.filter(BenefitEnrollment.employee_id == employee_id)
    if plan_id:
        query = query.filter(BenefitEnrollment.plan_id == plan_id)
    return query.all()


@router.post("/enrollments", response_model=BenefitEnrollmentResponse, status_code=status.HTTP_201_CREATED)
def create_enrollment(payload: BenefitEnrollmentCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    existing = db.query(BenefitEnrollment).filter(BenefitEnrollment.employee_id == payload.employee_id, BenefitEnrollment.plan_id == payload.plan_id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee already enrolled in this plan")
    enrollment = BenefitEnrollment(**payload.model_dump())
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.delete("/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_enrollment(enrollment_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    enrollment = db.query(BenefitEnrollment).filter(BenefitEnrollment.id == enrollment_id).first()
    if not enrollment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    db.delete(enrollment)
    db.commit()


@router.get("/claims", response_model=list[BenefitClaimResponse])
def list_claims(employee_id: Optional[int] = None, status: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(BenefitClaim)
    if employee_id:
        query = query.filter(BenefitClaim.employee_id == employee_id)
    if status:
        query = query.filter(BenefitClaim.status == status)
    return query.order_by(BenefitClaim.submitted_at.desc()).all()


@router.post("/claims", response_model=BenefitClaimResponse, status_code=status.HTTP_201_CREATED)
def create_claim(payload: BenefitClaimCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    enrollment = db.query(BenefitEnrollment).filter(BenefitEnrollment.employee_id == payload.employee_id, BenefitEnrollment.plan_id == payload.plan_id).first()
    if not enrollment:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee is not enrolled in this benefit plan")
    claim = BenefitClaim(**payload.model_dump())
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return claim


@router.get("/claims/{claim_id}", response_model=BenefitClaimResponse)
def get_claim(claim_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    claim = db.query(BenefitClaim).filter(BenefitClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


@router.put("/claims/{claim_id}", response_model=BenefitClaimResponse)
def update_claim(claim_id: int, payload: BenefitClaimUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    claim = db.query(BenefitClaim).filter(BenefitClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(claim, field, value)
    db.commit()
    db.refresh(claim)
    return claim


@router.put("/claims/{claim_id}/process", response_model=BenefitClaimResponse)
def process_claim(claim_id: int, new_status: str, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    if new_status not in ("approved", "rejected"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Status must be 'approved' or 'rejected'")
    claim = db.query(BenefitClaim).filter(BenefitClaim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    claim.status = new_status
    claim.processed_at = datetime.utcnow()
    db.commit()
    db.refresh(claim)
    return claim
