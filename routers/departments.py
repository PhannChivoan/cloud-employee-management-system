# Department CRUD routes including org chart structure
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, Department, Employee
from schemas import DepartmentCreate, DepartmentUpdate, DepartmentResponse, EmployeeResponse
from dependencies import get_current_user, require_hr_or_admin

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("/", response_model=list[DepartmentResponse])
def list_departments(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Department).all()


@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    department = Department(**payload.model_dump())
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


@router.get("/org-chart")
def get_org_chart(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    departments = db.query(Department).all()
    result = []
    for dept in departments:
        employees = db.query(Employee).filter(Employee.department_id == dept.id).all()
        result.append({
            "department": {"id": dept.id, "name": dept.name, "manager_id": dept.manager_id},
            "employees": [{"id": e.id, "name": f"{e.first_name} {e.last_name}", "job_title": e.job_title, "manager_id": e.manager_id} for e in employees]
        })
    return result


@router.get("/{department_id}", response_model=DepartmentResponse)
def get_department(department_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    dept = db.query(Department).filter(Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return dept


@router.put("/{department_id}", response_model=DepartmentResponse)
def update_department(department_id: int, payload: DepartmentUpdate, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    dept = db.query(Department).filter(Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(dept, field, value)
    db.commit()
    db.refresh(dept)
    return dept


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(department_id: int, db: Session = Depends(get_db), _: User = Depends(require_hr_or_admin)):
    dept = db.query(Department).filter(Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    db.delete(dept)
    db.commit()


@router.get("/{department_id}/employees", response_model=list[EmployeeResponse])
def get_department_employees(department_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    dept = db.query(Department).filter(Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    return db.query(Employee).filter(Employee.department_id == department_id).all()
