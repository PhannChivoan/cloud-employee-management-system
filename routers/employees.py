# Employee profile CRUD routes with photo upload support
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
from models import User, Employee
from schemas import EmployeeCreate, EmployeeUpdate, EmployeeResponse
from dependencies import get_current_user, require_hr_or_admin
import os, shutil, uuid

router = APIRouter(prefix="/employees", tags=["Employees"])
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")


@router.get("/", response_model=list[EmployeeResponse])
def list_employees(status: Optional[str] = None, department_id: Optional[int] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    query = db.query(Employee)
    if status:
        query = query.filter(Employee.status == status)
    if department_id:
        query = query.filter(Employee.department_id == department_id)
    return query.offset(skip).limit(limit).all()


@router.post("/", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    existing = db.query(Employee).filter(Employee.user_id == payload.user_id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Employee profile already exists for this user")
    employee = Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@router.get("/me", response_model=EmployeeResponse)
def get_my_employee(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No employee profile linked to your account")
    return employee


@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(employee_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return employee


@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(employee_id: int, payload: EmployeeUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    # Employees can only edit their own basic info; HR/Admin can edit all fields
    is_own = employee.user_id == current_user.id
    is_privileged = current_user.role in ("admin", "hr")
    if not is_own and not is_privileged:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    data = payload.model_dump(exclude_none=True)
    if is_own and not is_privileged:
        # Restrict self-edit to safe fields only
        allowed = {"first_name", "last_name", "phone", "address", "emergency_contact_name", "emergency_contact_phone"}
        data = {k: v for k, v in data.items() if k in allowed}
    for field, value in data.items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return employee


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    db.delete(employee)
    db.commit()


@router.post("/{employee_id}/photo")
def upload_photo(employee_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    os.makedirs(f"{UPLOAD_DIR}/photos", exist_ok=True)
    ext = file.filename.rsplit(".", 1)[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    disk_path = f"{UPLOAD_DIR}/photos/{filename}"
    with open(disk_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    employee.photo_url = f"photos/{filename}"
    db.commit()
    return {"photo_url": f"/uploads/photos/{filename}"}


@router.get("/{employee_id}/subordinates", response_model=list[EmployeeResponse])
def get_subordinates(employee_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return db.query(Employee).filter(Employee.manager_id == employee_id).all()
