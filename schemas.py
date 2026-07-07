# All Pydantic v2 schemas for request and response validation
from pydantic import BaseModel, ConfigDict, EmailStr, computed_field
from typing import Optional, List
from datetime import datetime, date


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    role: str = "employee"


class EmployeeBasic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str
    job_title: Optional[str] = None
    department_id: Optional[int] = None
    photo_url: Optional[str] = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: str
    is_active: bool
    created_at: datetime
    employee: Optional[EmployeeBasic] = None


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class PasswordReset(BaseModel):
    token: str
    new_password: str


class DepartmentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    manager_id: Optional[int] = None


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    manager_id: Optional[int] = None


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str] = None
    manager_id: Optional[int] = None
    created_at: datetime


class EmployeeCreate(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    phone: Optional[str] = None
    address: Optional[str] = None
    job_title: Optional[str] = None
    department_id: Optional[int] = None
    manager_id: Optional[int] = None
    start_date: Optional[date] = None
    employment_type: str = "full-time"
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    photo_url: Optional[str] = None
    job_title: Optional[str] = None
    department_id: Optional[int] = None
    manager_id: Optional[int] = None
    start_date: Optional[date] = None
    employment_type: Optional[str] = None
    status: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    first_name: str
    last_name: str
    phone: Optional[str] = None
    address: Optional[str] = None
    photo_url: Optional[str] = None
    job_title: Optional[str] = None
    department_id: Optional[int] = None
    manager_id: Optional[int] = None
    start_date: Optional[date] = None
    employment_type: str
    status: str
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    created_at: datetime


class AttendanceCreate(BaseModel):
    employee_id: int
    date: date
    work_type: str = "onsite"
    note: Optional[str] = None


class AttendanceClockIn(BaseModel):
    employee_id: int
    work_type: str = "onsite"
    note: Optional[str] = None


class AttendanceClockOut(BaseModel):
    employee_id: int


class AttendanceUpdate(BaseModel):
    clock_in: Optional[datetime] = None
    clock_out: Optional[datetime] = None
    hours_worked: Optional[float] = None
    overtime_hours: Optional[float] = None
    work_type: Optional[str] = None
    status: Optional[str] = None
    note: Optional[str] = None


class AttendanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    date: date
    clock_in: Optional[datetime] = None
    clock_out: Optional[datetime] = None
    hours_worked: float
    overtime_hours: float
    work_type: str
    status: str
    note: Optional[str] = None
    created_at: datetime


class LeaveTypeCreate(BaseModel):
    name: str
    days_allowed: Optional[int] = None
    max_days_per_year: Optional[int] = None
    is_paid: Optional[bool] = True
    description: Optional[str] = None


class LeaveTypeUpdate(BaseModel):
    name: Optional[str] = None
    days_allowed: Optional[int] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class LeaveTypeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    days_allowed: int
    description: Optional[str] = None
    is_active: bool

    @computed_field
    @property
    def max_days_per_year(self) -> int:
        return self.days_allowed


class LeaveBalanceCreate(BaseModel):
    employee_id: int
    leave_type_id: int
    year: int
    total_days: float


class LeaveBalanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    leave_type_id: int
    year: int
    total_days: float
    used_days: float
    remaining_days: float


class LeaveRequestCreate(BaseModel):
    employee_id: int
    leave_type_id: int
    start_date: date
    end_date: date
    days_count: float
    reason: Optional[str] = None


class LeaveRequestUpdate(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    days_count: Optional[float] = None
    reason: Optional[str] = None


class LeaveApproval(BaseModel):
    approved_by: Optional[int] = None


class LeaveRejection(BaseModel):
    approved_by: Optional[int] = None
    rejection_reason: Optional[str] = None


class LeaveRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    leave_type_id: int
    start_date: date
    end_date: date
    days_count: float
    reason: Optional[str] = None
    status: str
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    created_at: datetime


class SalaryCreate(BaseModel):
    employee_id: int
    basic_salary: float
    allowances: float = 0.0
    deductions: float = 0.0
    tax_rate: float = 0.0
    effective_date: Optional[date] = None


class SalaryUpdate(BaseModel):
    basic_salary: Optional[float] = None
    allowances: Optional[float] = None
    deductions: Optional[float] = None
    tax_rate: Optional[float] = None
    effective_date: Optional[date] = None


class SalaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    basic_salary: float
    allowances: float
    deductions: float
    tax_rate: float
    effective_date: Optional[date] = None
    created_at: datetime


class PayrollRunRequest(BaseModel):
    month: int
    year: int
    bonuses: Optional[dict] = {}


class PayrollRecordUpdate(BaseModel):
    bonuses: Optional[float] = None
    deductions: Optional[float] = None
    status: Optional[str] = None


class PayrollRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    month: int
    year: int
    basic_salary: float
    allowances: float
    bonuses: float
    deductions: float
    tax: float
    net_salary: float
    status: str
    generated_at: datetime
    paid_at: Optional[datetime] = None


class GoalCreate(BaseModel):
    employee_id: int
    created_by: int
    title: str
    description: Optional[str] = None
    target_date: Optional[date] = None
    status: str = "active"
    progress: int = 0


class GoalUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    target_date: Optional[date] = None
    status: Optional[str] = None
    progress: Optional[int] = None


class GoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    created_by: int
    title: str
    description: Optional[str] = None
    target_date: Optional[date] = None
    status: str
    progress: int
    created_at: datetime


class PerformanceReviewCreate(BaseModel):
    employee_id: int
    reviewer_id: int
    review_period: Optional[str] = None
    rating: Optional[float] = None
    feedback: Optional[str] = None
    review_type: str = "manager"


class PerformanceReviewUpdate(BaseModel):
    rating: Optional[float] = None
    feedback: Optional[str] = None
    status: Optional[str] = None


class PerformanceReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    reviewer_id: int
    review_period: Optional[str] = None
    rating: Optional[float] = None
    feedback: Optional[str] = None
    review_type: str
    status: str
    submitted_at: Optional[datetime] = None
    created_at: datetime


class AppraisalCreate(BaseModel):
    employee_id: int
    cycle_name: str
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    notes: Optional[str] = None


class AppraisalUpdate(BaseModel):
    cycle_name: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    overall_rating: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AppraisalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    cycle_name: str
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    overall_rating: Optional[float] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime


class JobCreate(BaseModel):
    title: str
    department_id: Optional[int] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    employment_type: str = "full-time"
    posted_by: Optional[int] = None


class JobUpdate(BaseModel):
    title: Optional[str] = None
    department_id: Optional[int] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    employment_type: Optional[str] = None
    status: Optional[str] = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    department_id: Optional[int] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    employment_type: str
    status: str
    posted_by: Optional[int] = None
    created_at: datetime


class ApplicantCreate(BaseModel):
    job_id: int
    name: str
    email: str
    phone: Optional[str] = None
    resume_url: Optional[str] = None
    notes: Optional[str] = None


class ApplicantUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    resume_url: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class ApplicantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    name: str
    email: str
    phone: Optional[str] = None
    resume_url: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime


class InterviewCreate(BaseModel):
    applicant_id: int
    interviewer_id: Optional[int] = None
    scheduled_at: datetime
    location: Optional[str] = None
    interview_type: str = "in-person"
    notes: Optional[str] = None


class InterviewUpdate(BaseModel):
    interviewer_id: Optional[int] = None
    scheduled_at: Optional[datetime] = None
    location: Optional[str] = None
    interview_type: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    result: Optional[str] = None


class InterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    applicant_id: int
    interviewer_id: Optional[int] = None
    scheduled_at: datetime
    location: Optional[str] = None
    interview_type: str
    status: str
    notes: Optional[str] = None
    result: Optional[str] = None
    created_at: datetime


class CourseCreate(BaseModel):
    title: str
    description: Optional[str] = None
    duration_hours: Optional[float] = None
    category: Optional[str] = None
    created_by: Optional[int] = None


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    duration_hours: Optional[float] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: Optional[str] = None
    duration_hours: Optional[float] = None
    category: Optional[str] = None
    is_active: bool
    created_at: datetime


class TrainingEnrollmentCreate(BaseModel):
    employee_id: int
    course_id: int


class TrainingEnrollmentUpdate(BaseModel):
    status: Optional[str] = None
    score: Optional[float] = None
    completed_at: Optional[datetime] = None


class TrainingEnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    course_id: int
    enrolled_at: datetime
    completed_at: Optional[datetime] = None
    status: str
    score: Optional[float] = None


class CertificationCreate(BaseModel):
    employee_id: int
    name: str
    issued_by: Optional[str] = None
    issued_date: Optional[date] = None
    expiry_date: Optional[date] = None
    file_url: Optional[str] = None


class CertificationUpdate(BaseModel):
    name: Optional[str] = None
    issued_by: Optional[str] = None
    issued_date: Optional[date] = None
    expiry_date: Optional[date] = None
    file_url: Optional[str] = None


class CertificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    name: str
    issued_by: Optional[str] = None
    issued_date: Optional[date] = None
    expiry_date: Optional[date] = None
    file_url: Optional[str] = None
    created_at: datetime


class DocumentCreate(BaseModel):
    employee_id: Optional[int] = None
    name: str
    document_type: Optional[str] = None
    file_url: Optional[str] = None
    uploaded_by: Optional[int] = None


class DocumentUpdate(BaseModel):
    name: Optional[str] = None
    document_type: Optional[str] = None
    file_url: Optional[str] = None
    version: Optional[int] = None


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: Optional[int] = None
    name: str
    document_type: Optional[str] = None
    file_url: Optional[str] = None
    file_size: Optional[int] = None
    version: int
    uploaded_by: Optional[int] = None
    created_at: datetime


class SignatureRequestCreate(BaseModel):
    document_id: int
    requested_by: int
    requested_from: int


class SignatureRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    document_id: int
    requested_by: int
    requested_from: int
    status: str
    signed_at: Optional[datetime] = None
    created_at: datetime


class BenefitPlanCreate(BaseModel):
    name: str
    plan_type: Optional[str] = None
    description: Optional[str] = None
    coverage: Optional[str] = None
    cost: float = 0.0


class BenefitPlanUpdate(BaseModel):
    name: Optional[str] = None
    plan_type: Optional[str] = None
    description: Optional[str] = None
    coverage: Optional[str] = None
    cost: Optional[float] = None
    is_active: Optional[bool] = None


class BenefitPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    plan_type: Optional[str] = None
    description: Optional[str] = None
    coverage: Optional[str] = None
    cost: float
    is_active: bool
    created_at: datetime


class BenefitEnrollmentCreate(BaseModel):
    employee_id: int
    plan_id: int


class BenefitEnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    plan_id: int
    enrolled_at: datetime
    status: str


class BenefitClaimCreate(BaseModel):
    employee_id: int
    plan_id: int
    amount: float
    description: Optional[str] = None


class BenefitClaimUpdate(BaseModel):
    amount: Optional[float] = None
    description: Optional[str] = None
    status: Optional[str] = None


class BenefitClaimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    plan_id: int
    amount: float
    description: Optional[str] = None
    status: str
    submitted_at: datetime
    processed_at: Optional[datetime] = None


class NotificationCreate(BaseModel):
    user_id: int
    title: str
    message: str
    notification_type: str = "info"


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime


class OnboardingTaskCreate(BaseModel):
    employee_id: int
    task_name: str
    category: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[date] = None


class OnboardingTaskUpdate(BaseModel):
    task_name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[date] = None
    is_completed: Optional[bool] = None


class OnboardingTaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    task_name: str
    category: Optional[str] = None
    description: Optional[str] = None
    is_completed: bool
    due_date: Optional[date] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
