# Analytics and reporting routes for dashboards and summaries
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import date
from database import get_db
from models import User, Employee, Attendance, LeaveRequest, PayrollRecord, Department
from dependencies import require_hr_or_admin

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/headcount")
def headcount_report(db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    total = db.query(Employee).count()
    active = db.query(Employee).filter(Employee.status == "active").count()
    inactive = db.query(Employee).filter(Employee.status == "inactive").count()
    by_dept = db.query(Department.name, func.count(Employee.id)).join(Employee, Employee.department_id == Department.id, isouter=True).group_by(Department.name).all()
    by_type = db.query(Employee.employment_type, func.count(Employee.id)).group_by(Employee.employment_type).all()
    return {"total_employees": total, "active": active, "inactive": inactive, "by_department": [{"department": d, "count": c} for d, c in by_dept], "by_employment_type": [{"type": t, "count": c} for t, c in by_type]}


@router.get("/turnover")
def turnover_report(year: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    total = db.query(Employee).count()
    terminated = db.query(Employee).filter(Employee.status == "inactive", Employee.updated_at >= start, Employee.updated_at <= end).count()
    hired = db.query(Employee).filter(Employee.start_date >= start, Employee.start_date <= end).count()
    turnover_rate = round((terminated / total * 100), 2) if total > 0 else 0
    return {"year": year, "total_employees": total, "new_hires": hired, "terminations": terminated, "turnover_rate_percent": turnover_rate}


@router.get("/payroll-summary")
def payroll_summary(year: int, month: Optional[int] = None, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    query = db.query(PayrollRecord).filter(PayrollRecord.year == year)
    if month:
        query = query.filter(PayrollRecord.month == month)
    records = query.all()
    total_gross = sum(r.basic_salary + r.allowances + r.bonuses for r in records)
    total_net = sum(r.net_salary for r in records)
    total_tax = sum(r.tax for r in records)
    total_deductions = sum(r.deductions for r in records)
    return {"year": year, "month": month, "total_employees_paid": len(records), "total_gross_salary": round(total_gross, 2), "total_net_salary": round(total_net, 2), "total_tax": round(total_tax, 2), "total_deductions": round(total_deductions, 2)}


@router.get("/attendance-summary")
def attendance_summary(year: int, month: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    start = date(year, month, 1)
    end = date(year, month, 28)
    records = db.query(Attendance).filter(Attendance.date >= start, Attendance.date <= end).all()
    total_hours = sum(r.hours_worked for r in records)
    total_overtime = sum(r.overtime_hours for r in records)
    present = sum(1 for r in records if r.status == "present")
    absent = sum(1 for r in records if r.status == "absent")
    remote = sum(1 for r in records if r.work_type == "remote")
    return {"year": year, "month": month, "total_records": len(records), "present_count": present, "absent_count": absent, "remote_days": remote, "total_hours_worked": round(total_hours, 2), "total_overtime_hours": round(total_overtime, 2)}


@router.get("/leave-summary")
def leave_summary(year: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    all_requests = db.query(LeaveRequest).filter(LeaveRequest.start_date >= start, LeaveRequest.end_date <= end).all()
    pending = sum(1 for r in all_requests if r.status == "pending")
    approved = sum(1 for r in all_requests if r.status == "approved")
    rejected = sum(1 for r in all_requests if r.status == "rejected")
    total_days_taken = sum(r.days_count for r in all_requests if r.status == "approved")
    return {"year": year, "total_requests": len(all_requests), "pending": pending, "approved": approved, "rejected": rejected, "total_leave_days_approved": round(total_days_taken, 1)}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    total_employees = db.query(Employee).filter(Employee.status == "active").count()
    pending_leaves = db.query(LeaveRequest).filter(LeaveRequest.status == "pending").count()
    today = date.today()
    present_today = db.query(Attendance).filter(Attendance.date == today, Attendance.status == "present").count()
    total_departments = db.query(Department).count()
    return {"active_employees": total_employees, "pending_leave_requests": pending_leaves, "present_today": present_today, "total_departments": total_departments}
