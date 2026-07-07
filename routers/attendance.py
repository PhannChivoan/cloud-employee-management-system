# Attendance tracking routes with clock-in, clock-out, and monthly summaries
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional
from datetime import datetime, date, timezone
from database import get_db
from models import User, Attendance, Employee
from schemas import AttendanceClockIn, AttendanceClockOut, AttendanceUpdate, AttendanceResponse
from dependencies import get_current_user

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post("/clock-in", response_model=AttendanceResponse, status_code=status.HTTP_201_CREATED)
def clock_in(payload: AttendanceClockIn, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    # Block a new clock-in if there's already an OPEN session (no clock_out yet),
    # regardless of what calendar date it was opened on. This avoids creating
    # duplicate "today" rows when the server's date rolls over mid-shift.
    open_record = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == payload.employee_id,
            Attendance.clock_in.isnot(None),
            Attendance.clock_out.is_(None),
        )
        .order_by(Attendance.clock_in.desc())
        .first()
    )
    if open_record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Already clocked in")

    today = date.today()
    record = Attendance(
        employee_id=payload.employee_id,
        date=today,
        clock_in=datetime.now(timezone.utc),
        work_type=payload.work_type,
        note=payload.note,
        status="present",
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/clock-out", response_model=AttendanceResponse)
def clock_out(payload: AttendanceClockOut, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    # Find the most recent OPEN session for this employee instead of filtering
    # by "today's" date. This fixes the bug where date.today() at clock-out time
    # doesn't match the date stored on the row created at clock-in time
    # (e.g. shift spans midnight, or server timezone differs from when the
    # row was written), which made clock-out incorrectly report
    # "No clock-in found for today" even though an open session exists.
    record = (
        db.query(Attendance)
        .filter(
            Attendance.employee_id == payload.employee_id,
            Attendance.clock_in.isnot(None),
            Attendance.clock_out.is_(None),
        )
        .order_by(Attendance.clock_in.desc())
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No open clock-in found")

    now = datetime.now(timezone.utc)
    record.clock_out = now
    # Strip tz from both sides so arithmetic works regardless of DB driver behavior
    clock_in_naive = record.clock_in.replace(tzinfo=None) if record.clock_in.tzinfo else record.clock_in
    now_naive = now.replace(tzinfo=None)
    hours = (now_naive - clock_in_naive).total_seconds() / 3600
    record.hours_worked = round(hours, 2)
    record.overtime_hours = round(max(0, hours - 8), 2)
    db.commit()
    db.refresh(record)
    return record


@router.get("/", response_model=list[AttendanceResponse])
def list_attendance(employee_id: Optional[int] = None, start_date: Optional[date] = None, end_date: Optional[date] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Attendance)
    if employee_id:
        query = query.filter(Attendance.employee_id == employee_id)
    if start_date:
        query = query.filter(Attendance.date >= start_date)
    if end_date:
        query = query.filter(Attendance.date <= end_date)
    return query.order_by(Attendance.date.desc()).offset(skip).limit(limit).all()


@router.get("/summary/{employee_id}/{year}/{month}")
def attendance_summary(employee_id: int, year: int, month: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(Attendance).filter(
        Attendance.employee_id == employee_id,
        Attendance.date >= date(year, month, 1),
        Attendance.date <= date(year, month, 31) if month != 2 else date(year, month, 29)
    ).all()
    total_hours = sum(r.hours_worked for r in records)
    total_overtime = sum(r.overtime_hours for r in records)
    present_days = sum(1 for r in records if r.status == "present")
    absent_days = sum(1 for r in records if r.status == "absent")
    return {"employee_id": employee_id, "year": year, "month": month, "present_days": present_days, "absent_days": absent_days, "total_hours": round(total_hours, 2), "total_overtime_hours": round(total_overtime, 2)}


@router.get("/{attendance_id}", response_model=AttendanceResponse)
def get_attendance(attendance_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    return record


@router.put("/{attendance_id}", response_model=AttendanceResponse)
def update_attendance(attendance_id: int, payload: AttendanceUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


@router.delete("/{attendance_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attendance(attendance_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    db.delete(record)
    db.commit()