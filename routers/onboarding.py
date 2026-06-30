# Onboarding and offboarding task management routes
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, OnboardingTask
from schemas import OnboardingTaskCreate, OnboardingTaskUpdate, OnboardingTaskResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/onboarding", tags=["Onboarding"])


@router.get("/tasks", response_model=list[OnboardingTaskResponse])
def list_tasks(employee_id: Optional[int] = None, category: Optional[str] = None, is_completed: Optional[bool] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(OnboardingTask)
    if employee_id:
        query = query.filter(OnboardingTask.employee_id == employee_id)
    if category:
        query = query.filter(OnboardingTask.category == category)
    if is_completed is not None:
        query = query.filter(OnboardingTask.is_completed == is_completed)
    return query.all()


@router.post("/tasks", response_model=OnboardingTaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(payload: OnboardingTaskCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    task = OnboardingTask(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/bulk", response_model=list[OnboardingTaskResponse], status_code=status.HTTP_201_CREATED)
def bulk_create_tasks(employee_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    default_tasks = [
        {"task_name": "Complete personal information form", "category": "HR"},
        {"task_name": "Submit government-issued ID", "category": "HR"},
        {"task_name": "Sign employment contract", "category": "Legal"},
        {"task_name": "Set up company email account", "category": "IT"},
        {"task_name": "Configure workstation and equipment", "category": "IT"},
        {"task_name": "Complete security and IT orientation", "category": "IT"},
        {"task_name": "Enroll in benefits plan", "category": "Benefits"},
        {"task_name": "Complete workplace safety training", "category": "Training"},
        {"task_name": "Meet with direct manager", "category": "Orientation"},
        {"task_name": "Review company policies and handbook", "category": "Orientation"},
    ]
    tasks = [OnboardingTask(employee_id=employee_id, **t) for t in default_tasks]
    db.add_all(tasks)
    db.commit()
    for t in tasks:
        db.refresh(t)
    return tasks


@router.get("/tasks/{task_id}", response_model=OnboardingTaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    task = db.query(OnboardingTask).filter(OnboardingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.put("/tasks/{task_id}", response_model=OnboardingTaskResponse)
def update_task(task_id: int, payload: OnboardingTaskUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    task = db.query(OnboardingTask).filter(OnboardingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.put("/tasks/{task_id}/complete", response_model=OnboardingTaskResponse)
def complete_task(task_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    task = db.query(OnboardingTask).filter(OnboardingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    task.is_completed = True
    task.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    task = db.query(OnboardingTask).filter(OnboardingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    db.delete(task)
    db.commit()


@router.get("/tasks/employee/{employee_id}/progress")
def onboarding_progress(employee_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tasks = db.query(OnboardingTask).filter(OnboardingTask.employee_id == employee_id).all()
    total = len(tasks)
    completed = sum(1 for t in tasks if t.is_completed)
    pending = total - completed
    percent = round((completed / total * 100), 1) if total > 0 else 0
    return {"employee_id": employee_id, "total_tasks": total, "completed": completed, "pending": pending, "completion_percent": percent}
