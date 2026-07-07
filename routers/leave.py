# Leave management routes for types, balances, requests, and approval workflows
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, LeaveType, LeaveBalance, LeaveRequest
from schemas import LeaveTypeCreate, LeaveTypeUpdate, LeaveTypeResponse, LeaveBalanceCreate, LeaveBalanceResponse, LeaveRequestCreate, LeaveRequestUpdate, LeaveApproval, LeaveRejection, LeaveRequestResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/leave", tags=["Leave Management"])


@router.get("/types", response_model=list[LeaveTypeResponse])
def list_leave_types(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(LeaveType).all()


@router.post("/types", response_model=LeaveTypeResponse, status_code=status.HTTP_201_CREATED)
def create_leave_type(payload: LeaveTypeCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    days = payload.days_allowed or payload.max_days_per_year or 0
    leave_type = LeaveType(name=payload.name, days_allowed=days, description=payload.description)
    db.add(leave_type)
    db.commit()
    db.refresh(leave_type)
    return leave_type


@router.put("/types/{type_id}", response_model=LeaveTypeResponse)
def update_leave_type(type_id: int, payload: LeaveTypeUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    leave_type = db.query(LeaveType).filter(LeaveType.id == type_id).first()
    if not leave_type:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave type not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(leave_type, field, value)
    db.commit()
    db.refresh(leave_type)
    return leave_type


@router.delete("/types/{type_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_leave_type(type_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    leave_type = db.query(LeaveType).filter(LeaveType.id == type_id).first()
    if not leave_type:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave type not found")
    db.delete(leave_type)
    db.commit()


@router.get("/balances", response_model=list[LeaveBalanceResponse])
def list_balances(employee_id: Optional[int] = None, year: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(LeaveBalance)
    if employee_id:
        query = query.filter(LeaveBalance.employee_id == employee_id)
    if year:
        query = query.filter(LeaveBalance.year == year)
    return query.all()


@router.post("/balances", response_model=LeaveBalanceResponse, status_code=status.HTTP_201_CREATED)
def create_balance(payload: LeaveBalanceCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    balance = LeaveBalance(**payload.model_dump(), remaining_days=payload.total_days)
    db.add(balance)
    db.commit()
    db.refresh(balance)
    return balance


@router.get("/requests", response_model=list[LeaveRequestResponse])
def list_leave_requests(employee_id: Optional[int] = None, status: Optional[str] = None, status_filter: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(LeaveRequest)
    if employee_id:
        query = query.filter(LeaveRequest.employee_id == employee_id)
    effective_status = status or status_filter
    if effective_status:
        query = query.filter(LeaveRequest.status == effective_status)
    return query.order_by(LeaveRequest.created_at.desc()).all()


@router.post("/requests", response_model=LeaveRequestResponse, status_code=status.HTTP_201_CREATED)
def create_leave_request(payload: LeaveRequestCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    balance = db.query(LeaveBalance).filter(LeaveBalance.employee_id == payload.employee_id, LeaveBalance.leave_type_id == payload.leave_type_id).first()
    if balance and balance.remaining_days < payload.days_count:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient leave balance")
    request = LeaveRequest(**payload.model_dump())
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@router.get("/requests/{request_id}", response_model=LeaveRequestResponse)
def get_leave_request(request_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    request = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    return request


@router.put("/requests/{request_id}", response_model=LeaveRequestResponse)
def update_leave_request(request_id: int, payload: LeaveRequestUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    request = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    if request.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot update a processed request")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(request, field, value)
    db.commit()
    db.refresh(request)
    return request


@router.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_leave_request(request_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    request = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    db.delete(request)
    db.commit()


@router.put("/requests/{request_id}/approve", response_model=LeaveRequestResponse)
def approve_leave(request_id: int, payload: LeaveApproval, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    request = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    if request.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request already processed")
    request.status = "approved"
    request.approved_by = payload.approved_by
    request.approved_at = datetime.utcnow()
    balance = db.query(LeaveBalance).filter(LeaveBalance.employee_id == request.employee_id, LeaveBalance.leave_type_id == request.leave_type_id).first()
    if balance:
        balance.used_days += request.days_count
        balance.remaining_days = balance.total_days - balance.used_days
    db.commit()
    db.refresh(request)
    return request


@router.put("/requests/{request_id}/reject", response_model=LeaveRequestResponse)
def reject_leave(request_id: int, payload: LeaveRejection, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    request = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    if request.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request already processed")
    request.status = "rejected"
    request.approved_by = payload.approved_by
    request.rejection_reason = payload.rejection_reason
    request.approved_at = datetime.utcnow()
    db.commit()
    db.refresh(request)
    return request
