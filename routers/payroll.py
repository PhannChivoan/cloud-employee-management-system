# Payroll routes for salary management, payroll processing, and payslips
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from models import User, Salary, PayrollRecord, Employee
from schemas import SalaryCreate, SalaryUpdate, SalaryResponse, PayrollRunRequest, PayrollRecordUpdate, PayrollRecordResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/payroll", tags=["Payroll"])


def _is_hr_or_admin(user: User) -> bool:
    return getattr(user, "role", None) in ("hr", "admin")


def _owns_employee_id(user: User, employee_id: Optional[int]) -> bool:
    """True if `employee_id` belongs to the requesting user's own employee record."""
    own_emp = getattr(user, "employee", None)
    return bool(own_emp and employee_id is not None and own_emp.id == employee_id)


@router.get("/salary", response_model=list[SalaryResponse])
def list_salaries(employee_id: Optional[int] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # HR/Admin can list any employee's salary (or all, if employee_id omitted).
    # A regular employee may only fetch their OWN salary record, and must
    # supply their own employee_id explicitly (no employee_id => no access,
    # to avoid accidentally leaking every salary to a non-HR caller).
    if not _is_hr_or_admin(user):
        if not _owns_employee_id(user, employee_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="HR or Admin access required")
    query = db.query(Salary)
    if employee_id:
        query = query.filter(Salary.employee_id == employee_id)
    return query.all()


@router.post("/salary", response_model=SalaryResponse, status_code=status.HTTP_201_CREATED)
def create_salary(payload: SalaryCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    existing = db.query(Salary).filter(Salary.employee_id == payload.employee_id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Salary already defined for this employee")
    salary = Salary(**payload.model_dump())
    db.add(salary)
    db.commit()
    db.refresh(salary)
    return salary


@router.get("/salary/{salary_id}", response_model=SalaryResponse)
def get_salary(salary_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    salary = db.query(Salary).filter(Salary.id == salary_id).first()
    if not salary:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Salary not found")
    return salary


@router.put("/salary/{salary_id}", response_model=SalaryResponse)
def update_salary(salary_id: int, payload: SalaryUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    salary = db.query(Salary).filter(Salary.id == salary_id).first()
    if not salary:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Salary not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(salary, field, value)
    db.commit()
    db.refresh(salary)
    return salary


@router.delete("/salary/{salary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_salary(salary_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    salary = db.query(Salary).filter(Salary.id == salary_id).first()
    if not salary:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Salary not found")
    db.delete(salary)
    db.commit()


@router.post("/run", response_model=list[PayrollRecordResponse], status_code=status.HTTP_201_CREATED)
def run_payroll(payload: PayrollRunRequest, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    existing = db.query(PayrollRecord).filter(PayrollRecord.month == payload.month, PayrollRecord.year == payload.year).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Payroll for {payload.month}/{payload.year} already generated")
    employees = db.query(Employee).filter(Employee.status == "active").all()
    records = []
    for emp in employees:
        if not emp.salary:
            continue
        s = emp.salary
        bonus = payload.bonuses.get(str(emp.id), 0) if payload.bonuses else 0
        gross = s.basic_salary + s.allowances + bonus
        tax = round(gross * (s.tax_rate / 100), 2)
        net = round(gross - s.deductions - tax, 2)
        record = PayrollRecord(employee_id=emp.id, month=payload.month, year=payload.year, basic_salary=s.basic_salary, allowances=s.allowances, bonuses=bonus, deductions=s.deductions, tax=tax, net_salary=net, status="draft")
        db.add(record)
        records.append(record)
    db.commit()
    for r in records:
        db.refresh(r)
    return records


@router.get("/records", response_model=list[PayrollRecordResponse])
def list_payroll_records(employee_id: Optional[int] = None, month: Optional[int] = None, year: Optional[int] = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Same self-service rule as /salary: HR/Admin see anything, employees may
    # only pull their own records (must pass their own employee_id).
    if not _is_hr_or_admin(user):
        if not _owns_employee_id(user, employee_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="HR or Admin access required")
    query = db.query(PayrollRecord)
    if employee_id:
        query = query.filter(PayrollRecord.employee_id == employee_id)
    if month:
        query = query.filter(PayrollRecord.month == month)
    if year:
        query = query.filter(PayrollRecord.year == year)
    return query.order_by(PayrollRecord.year.desc(), PayrollRecord.month.desc()).all()


@router.get("/records/{record_id}", response_model=PayrollRecordResponse)
def get_payroll_record(record_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    record = db.query(PayrollRecord).filter(PayrollRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found")
    return record


@router.put("/records/{record_id}", response_model=PayrollRecordResponse)
def update_payroll_record(record_id: int, payload: PayrollRecordUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    record = db.query(PayrollRecord).filter(PayrollRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


@router.put("/records/{record_id}/pay", response_model=PayrollRecordResponse)
def mark_as_paid(record_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    record = db.query(PayrollRecord).filter(PayrollRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll record not found")
    record.status = "paid"
    record.paid_at = datetime.utcnow()
    db.commit()
    db.refresh(record)
    return record


@router.get("/payslip/{employee_id}/{year}/{month}", response_model=PayrollRecordResponse)
def get_payslip(employee_id: int, year: int, month: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    record = db.query(PayrollRecord).filter(PayrollRecord.employee_id == employee_id, PayrollRecord.year == year, PayrollRecord.month == month).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payslip not found")
    return record