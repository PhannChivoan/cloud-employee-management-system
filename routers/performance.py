# Performance management routes for goals, reviews, and appraisal cycles
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, Goal, PerformanceReview, Appraisal
from schemas import GoalCreate, GoalUpdate, GoalResponse, PerformanceReviewCreate, PerformanceReviewUpdate, PerformanceReviewResponse, AppraisalCreate, AppraisalUpdate, AppraisalResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/performance", tags=["Performance Management"])


@router.get("/goals", response_model=list[GoalResponse])
def list_goals(employee_id: Optional[int] = None, status: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Goal)
    if employee_id:
        query = query.filter(Goal.employee_id == employee_id)
    if status:
        query = query.filter(Goal.status == status)
    return query.all()


@router.post("/goals", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(payload: GoalCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    goal = Goal(**payload.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@router.get("/goals/{goal_id}", response_model=GoalResponse)
def get_goal(goal_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
    return goal


@router.put("/goals/{goal_id}", response_model=GoalResponse)
def update_goal(goal_id: int, payload: GoalUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return goal


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(goal_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
    db.delete(goal)
    db.commit()


@router.get("/reviews", response_model=list[PerformanceReviewResponse])
def list_reviews(employee_id: Optional[int] = None, reviewer_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(PerformanceReview)
    if employee_id:
        query = query.filter(PerformanceReview.employee_id == employee_id)
    if reviewer_id:
        query = query.filter(PerformanceReview.reviewer_id == reviewer_id)
    return query.all()


@router.post("/reviews", response_model=PerformanceReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(payload: PerformanceReviewCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    review = PerformanceReview(**payload.model_dump())
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@router.get("/reviews/{review_id}", response_model=PerformanceReviewResponse)
def get_review(review_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    review = db.query(PerformanceReview).filter(PerformanceReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return review


@router.put("/reviews/{review_id}", response_model=PerformanceReviewResponse)
def update_review(review_id: int, payload: PerformanceReviewUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    review = db.query(PerformanceReview).filter(PerformanceReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(review, field, value)
    db.commit()
    db.refresh(review)
    return review


@router.put("/reviews/{review_id}/submit", response_model=PerformanceReviewResponse)
def submit_review(review_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    review = db.query(PerformanceReview).filter(PerformanceReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    review.status = "submitted"
    review.submitted_at = datetime.utcnow()
    db.commit()
    db.refresh(review)
    return review


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    review = db.query(PerformanceReview).filter(PerformanceReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    db.delete(review)
    db.commit()


@router.get("/appraisals", response_model=list[AppraisalResponse])
def list_appraisals(employee_id: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Appraisal)
    if employee_id:
        query = query.filter(Appraisal.employee_id == employee_id)
    return query.all()


@router.post("/appraisals", response_model=AppraisalResponse, status_code=status.HTTP_201_CREATED)
def create_appraisal(payload: AppraisalCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    appraisal = Appraisal(**payload.model_dump())
    db.add(appraisal)
    db.commit()
    db.refresh(appraisal)
    return appraisal


@router.get("/appraisals/{appraisal_id}", response_model=AppraisalResponse)
def get_appraisal(appraisal_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    appraisal = db.query(Appraisal).filter(Appraisal.id == appraisal_id).first()
    if not appraisal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appraisal not found")
    return appraisal


@router.put("/appraisals/{appraisal_id}", response_model=AppraisalResponse)
def update_appraisal(appraisal_id: int, payload: AppraisalUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    appraisal = db.query(Appraisal).filter(Appraisal.id == appraisal_id).first()
    if not appraisal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appraisal not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(appraisal, field, value)
    db.commit()
    db.refresh(appraisal)
    return appraisal


@router.delete("/appraisals/{appraisal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appraisal(appraisal_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    appraisal = db.query(Appraisal).filter(Appraisal.id == appraisal_id).first()
    if not appraisal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appraisal not found")
    db.delete(appraisal)
    db.commit()
