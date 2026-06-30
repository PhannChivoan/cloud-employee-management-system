from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from database import engine, Base
import models
from routers import auth_router, employees, departments, attendance, leave, payroll, performance, recruitment, training, documents, benefits, reports, notifications, onboarding, settings as settings_router
import os
from sqlalchemy import text

Base.metadata.create_all(bind=engine)

# Apply any column additions that create_all misses (existing tables)
_migrations = [
    "ALTER TABLE documents ADD COLUMN IF NOT EXISTS file_size INTEGER",
    "ALTER TABLE employees ADD COLUMN IF NOT EXISTS employment_type VARCHAR(50) DEFAULT 'full-time'",
    "ALTER TABLE employees ADD COLUMN IF NOT EXISTS address TEXT",
    "ALTER TABLE employees ADD COLUMN IF NOT EXISTS emergency_contact_name VARCHAR(255)",
    "ALTER TABLE employees ADD COLUMN IF NOT EXISTS emergency_contact_phone VARCHAR(50)",
]
with engine.connect() as _conn:
    for _sql in _migrations:
        try:
            _conn.execute(text(_sql))
        except Exception:
            pass
    _conn.commit()

app = FastAPI(title="Employee Management System API", version="1.0.0")
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("static/js", exist_ok=True)
os.makedirs("uploads/photos", exist_ok=True)
os.makedirs("uploads/documents", exist_ok=True)
os.makedirs("uploads/certifications", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth_router.router)
app.include_router(employees.router)
app.include_router(departments.router)
app.include_router(attendance.router)
app.include_router(leave.router)
app.include_router(payroll.router)
app.include_router(performance.router)
app.include_router(recruitment.router)
app.include_router(training.router)
app.include_router(documents.router)
app.include_router(benefits.router)
app.include_router(reports.router)
app.include_router(notifications.router)
app.include_router(onboarding.router)
app.include_router(settings_router.router)


# ── Page routes ────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return RedirectResponse(url="/login")


@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {})


@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html", {})


@app.get("/dashboard")
def dashboard(request: Request):
    return templates.TemplateResponse(request, "admin_dashboard.html", {})


@app.get("/my/dashboard")
def my_dashboard(request: Request):
    return templates.TemplateResponse(request, "my_dashboard.html", {})


@app.get("/directory")
def directory(request: Request):
    return templates.TemplateResponse(request, "employee_directory.html", {})


@app.get("/departments")
def departments_page(request: Request):
    return templates.TemplateResponse(request, "department_management.html", {})


@app.get("/attendance")
def attendance_page(request: Request):
    return templates.TemplateResponse(request, "attendance_management.html", {})


@app.get("/leave")
def leave_page(request: Request):
    return templates.TemplateResponse(request, "leave_management.html", {})


@app.get("/payroll")
def payroll_page(request: Request):
    return templates.TemplateResponse(request, "payroll_management.html", {})


@app.get("/payslip/{employee_id}")
def payslip_page(request: Request, employee_id: int):
    return templates.TemplateResponse(request, "employee_payslip.html", {"employee_id": employee_id})


@app.get("/performance")
def performance_page(request: Request):
    return templates.TemplateResponse(request, "performance_review_form.html", {})


@app.get("/recruitment")
def recruitment_page(request: Request):
    return templates.TemplateResponse(request, "recruitment_pipeline.html", {})


@app.get("/training")
def training_page(request: Request):
    return templates.TemplateResponse(request, "training_catalog.html", {})


@app.get("/onboarding")
def onboarding_page(request: Request):
    return templates.TemplateResponse(request, "onboarding_checklist.html", {})


@app.get("/org-chart")
def org_chart_page(request: Request):
    return templates.TemplateResponse(request, "organizational_chart.html", {})


@app.get("/documents")
def documents_page(request: Request):
    return templates.TemplateResponse(request, "documents.html", {})


@app.get("/benefits")
def benefits_page(request: Request):
    return templates.TemplateResponse(request, "benefits.html", {})


@app.get("/reports")
def reports_page(request: Request):
    return templates.TemplateResponse(request, "reports.html", {})


@app.get("/notifications")
def notifications_page(request: Request):
    return templates.TemplateResponse(request, "notifications.html", {})


@app.get("/settings")
def settings_page(request: Request):
    return templates.TemplateResponse(request, "settings.html", {})


@app.get("/profile")
def profile_page(request: Request):
    return templates.TemplateResponse(request, "profile.html", {})


# ── Employee self-service pages ────────────────────────────────────────────────

@app.get("/my/attendance")
def my_attendance(request: Request):
    return templates.TemplateResponse(request, "my_attendance.html", {})


@app.get("/my/leave")
def my_leave(request: Request):
    return templates.TemplateResponse(request, "my_leave.html", {})


@app.get("/my/payroll")
def my_payroll(request: Request):
    return templates.TemplateResponse(request, "my_payroll.html", {})


@app.get("/my/performance")
def my_performance(request: Request):
    return templates.TemplateResponse(request, "my_performance.html", {})


@app.get("/my/documents")
def my_documents(request: Request):
    return templates.TemplateResponse(request, "my_documents.html", {})


@app.get("/my/benefits")
def my_benefits(request: Request):
    return templates.TemplateResponse(request, "my_benefits.html", {})


# ── First-run admin setup (only works when no users exist) ─────────────────────

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from fastapi import Depends
from schemas import UserCreate
from auth import get_password_hash

@app.post("/auth/setup", tags=["Setup"])
def setup_first_admin(payload: UserCreate, db: Session = Depends(get_db)):
    from models import User
    if db.query(User).count() > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Setup already complete. Use /auth/register with an admin token.",
        )
    user = User(
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Admin account created", "email": user.email, "role": user.role}
