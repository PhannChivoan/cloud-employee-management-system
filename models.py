# All SQLAlchemy ORM models for the Employee Management System
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="employee")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    manager_id = Column(Integer, ForeignKey("employees.id", use_alter=True, name="fk_dept_manager"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employees = relationship("Employee", back_populates="department", foreign_keys="Employee.department_id")
    manager = relationship("Employee", foreign_keys=[manager_id], primaryjoin="Department.manager_id == Employee.id")


class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(20))
    address = Column(Text)
    photo_url = Column(String(500))
    job_title = Column(String(100))
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    start_date = Column(Date)
    employment_type = Column(String(50), default="full-time")
    status = Column(String(50), default="active")
    emergency_contact_name = Column(String(100))
    emergency_contact_phone = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    user = relationship("User", back_populates="employee")
    department = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    manager = relationship("Employee", remote_side="Employee.id", foreign_keys=[manager_id], primaryjoin="Employee.manager_id == Employee.id")
    subordinates = relationship("Employee", foreign_keys="Employee.manager_id", primaryjoin="Employee.id == Employee.manager_id")
    attendance_records = relationship("Attendance", back_populates="employee", cascade="all, delete-orphan")
    leave_requests = relationship("LeaveRequest", back_populates="employee", foreign_keys="LeaveRequest.employee_id", cascade="all, delete-orphan")
    leave_balances = relationship("LeaveBalance", back_populates="employee", cascade="all, delete-orphan")
    salary = relationship("Salary", back_populates="employee", uselist=False, cascade="all, delete-orphan")
    payroll_records = relationship("PayrollRecord", back_populates="employee", cascade="all, delete-orphan")
    goals = relationship("Goal", back_populates="employee", foreign_keys="Goal.employee_id", cascade="all, delete-orphan")
    reviews_received = relationship("PerformanceReview", back_populates="employee", foreign_keys="PerformanceReview.employee_id", cascade="all, delete-orphan")
    reviews_given = relationship("PerformanceReview", back_populates="reviewer", foreign_keys="PerformanceReview.reviewer_id")
    appraisals = relationship("Appraisal", back_populates="employee", cascade="all, delete-orphan")
    training_enrollments = relationship("TrainingEnrollment", back_populates="employee", cascade="all, delete-orphan")
    certifications = relationship("Certification", back_populates="employee", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="employee", foreign_keys="Document.employee_id", cascade="all, delete-orphan")
    benefit_enrollments = relationship("BenefitEnrollment", back_populates="employee", cascade="all, delete-orphan")
    benefit_claims = relationship("BenefitClaim", back_populates="employee", cascade="all, delete-orphan")
    onboarding_tasks = relationship("OnboardingTask", back_populates="employee", cascade="all, delete-orphan")


class Attendance(Base):
    __tablename__ = "attendance"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    date = Column(Date, nullable=False)
    clock_in = Column(DateTime(timezone=True))
    clock_out = Column(DateTime(timezone=True))
    hours_worked = Column(Float, default=0.0)
    overtime_hours = Column(Float, default=0.0)
    work_type = Column(String(50), default="onsite")
    status = Column(String(50), default="present")
    note = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="attendance_records")


class LeaveType(Base):
    __tablename__ = "leave_types"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    days_allowed = Column(Integer, nullable=False)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    leave_balances = relationship("LeaveBalance", back_populates="leave_type")
    leave_requests = relationship("LeaveRequest", back_populates="leave_type")


class LeaveBalance(Base):
    __tablename__ = "leave_balances"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False)
    year = Column(Integer, nullable=False)
    total_days = Column(Float, nullable=False)
    used_days = Column(Float, default=0.0)
    remaining_days = Column(Float, default=0.0)
    employee = relationship("Employee", back_populates="leave_balances")
    leave_type = relationship("LeaveType", back_populates="leave_balances")


class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    days_count = Column(Float, nullable=False)
    reason = Column(Text)
    status = Column(String(50), default="pending")
    approved_by = Column(Integer, ForeignKey("employees.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True))
    rejection_reason = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="leave_requests", foreign_keys=[employee_id])
    approver = relationship("Employee", foreign_keys=[approved_by])
    leave_type = relationship("LeaveType", back_populates="leave_requests")


class Salary(Base):
    __tablename__ = "salaries"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), unique=True, nullable=False)
    basic_salary = Column(Float, nullable=False)
    allowances = Column(Float, default=0.0)
    deductions = Column(Float, default=0.0)
    tax_rate = Column(Float, default=0.0)
    effective_date = Column(Date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="salary")


class PayrollRecord(Base):
    __tablename__ = "payroll_records"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    basic_salary = Column(Float, nullable=False)
    allowances = Column(Float, default=0.0)
    bonuses = Column(Float, default=0.0)
    deductions = Column(Float, default=0.0)
    tax = Column(Float, default=0.0)
    net_salary = Column(Float, nullable=False)
    status = Column(String(50), default="draft")
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    paid_at = Column(DateTime(timezone=True))
    employee = relationship("Employee", back_populates="payroll_records")


class Goal(Base):
    __tablename__ = "goals"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("employees.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    target_date = Column(Date)
    status = Column(String(50), default="active")
    progress = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="goals", foreign_keys=[employee_id])
    creator = relationship("Employee", foreign_keys=[created_by])


class PerformanceReview(Base):
    __tablename__ = "performance_reviews"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    review_period = Column(String(100))
    rating = Column(Float)
    feedback = Column(Text)
    review_type = Column(String(50), default="manager")
    status = Column(String(50), default="pending")
    submitted_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    employee = relationship("Employee", back_populates="reviews_received", foreign_keys=[employee_id])
    reviewer = relationship("Employee", back_populates="reviews_given", foreign_keys=[reviewer_id])


class Appraisal(Base):
    __tablename__ = "appraisals"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    cycle_name = Column(String(255), nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    overall_rating = Column(Float)
    status = Column(String(50), default="open")
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="appraisals")


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    description = Column(Text)
    requirements = Column(Text)
    employment_type = Column(String(50), default="full-time")
    status = Column(String(50), default="open")
    posted_by = Column(Integer, ForeignKey("employees.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    department = relationship("Department")
    poster = relationship("Employee", foreign_keys=[posted_by])
    applicants = relationship("Applicant", back_populates="job", cascade="all, delete-orphan")


class Applicant(Base):
    __tablename__ = "applicants"
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    phone = Column(String(20))
    resume_url = Column(String(500))
    status = Column(String(50), default="applied")
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    job = relationship("Job", back_populates="applicants")
    interviews = relationship("Interview", back_populates="applicant", cascade="all, delete-orphan")


class Interview(Base):
    __tablename__ = "interviews"
    id = Column(Integer, primary_key=True, index=True)
    applicant_id = Column(Integer, ForeignKey("applicants.id"), nullable=False)
    interviewer_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    location = Column(String(255))
    interview_type = Column(String(50), default="in-person")
    status = Column(String(50), default="scheduled")
    notes = Column(Text)
    result = Column(String(50))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    applicant = relationship("Applicant", back_populates="interviews")
    interviewer = relationship("Employee", foreign_keys=[interviewer_id])


class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    duration_hours = Column(Float)
    category = Column(String(100))
    created_by = Column(Integer, ForeignKey("employees.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    creator = relationship("Employee", foreign_keys=[created_by])
    enrollments = relationship("TrainingEnrollment", back_populates="course", cascade="all, delete-orphan")


class TrainingEnrollment(Base):
    __tablename__ = "training_enrollments"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    enrolled_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    status = Column(String(50), default="enrolled")
    score = Column(Float)
    employee = relationship("Employee", back_populates="training_enrollments")
    course = relationship("Course", back_populates="enrollments")


class Certification(Base):
    __tablename__ = "certifications"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    name = Column(String(255), nullable=False)
    issued_by = Column(String(255))
    issued_date = Column(Date)
    expiry_date = Column(Date)
    file_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    employee = relationship("Employee", back_populates="certifications")


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    name = Column(String(255), nullable=False)
    document_type = Column(String(100))
    file_url = Column(String(500))
    file_size = Column(Integer, nullable=True)
    version = Column(Integer, default=1)
    uploaded_by = Column(Integer, ForeignKey("employees.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    employee = relationship("Employee", back_populates="documents", foreign_keys=[employee_id])
    uploader = relationship("Employee", foreign_keys=[uploaded_by])
    signature_requests = relationship("SignatureRequest", back_populates="document", cascade="all, delete-orphan")


class SignatureRequest(Base):
    __tablename__ = "signature_requests"
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    requested_by = Column(Integer, ForeignKey("employees.id"), nullable=False)
    requested_from = Column(Integer, ForeignKey("employees.id"), nullable=False)
    status = Column(String(50), default="pending")
    signed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    document = relationship("Document", back_populates="signature_requests")
    requester = relationship("Employee", foreign_keys=[requested_by])
    signee = relationship("Employee", foreign_keys=[requested_from])


class BenefitPlan(Base):
    __tablename__ = "benefit_plans"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    plan_type = Column(String(100))
    description = Column(Text)
    coverage = Column(Text)
    cost = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    enrollments = relationship("BenefitEnrollment", back_populates="plan", cascade="all, delete-orphan")
    claims = relationship("BenefitClaim", back_populates="plan")


class BenefitEnrollment(Base):
    __tablename__ = "benefit_enrollments"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("benefit_plans.id"), nullable=False)
    enrolled_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String(50), default="active")
    employee = relationship("Employee", back_populates="benefit_enrollments")
    plan = relationship("BenefitPlan", back_populates="enrollments")


class BenefitClaim(Base):
    __tablename__ = "benefit_claims"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    plan_id = Column(Integer, ForeignKey("benefit_plans.id"), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(Text)
    status = Column(String(50), default="pending")
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))
    employee = relationship("Employee", back_populates="benefit_claims")
    plan = relationship("BenefitPlan", back_populates="claims")


class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(100), default="info")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    user = relationship("User", back_populates="notifications")


class OnboardingTask(Base):
    __tablename__ = "onboarding_tasks"
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    task_name = Column(String(255), nullable=False)
    category = Column(String(100))
    description = Column(Text)
    is_completed = Column(Boolean, default=False)
    due_date = Column(Date)
    completed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    employee = relationship("Employee", back_populates="onboarding_tasks")


class AppSetting(Base):
    __tablename__ = "app_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
