from __future__ import annotations

import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import List, Optional
from enum import Enum

class AttendanceStatus(str, Enum):
    PRESENT = "Present"
    ABSENT = "Absent"

# Employee Schemas
class EmployeeBase(BaseModel):
    employee_id: str = Field(..., min_length=1, description="Unique employee identifier")
    full_name: str = Field(..., min_length=1, description="Employee full name")
    email: EmailStr = Field(..., description="Employee email address")
    department: str = Field(..., min_length=1, description="Employee department")
    
    @field_validator('employee_id', 'full_name', 'department')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeResponse(EmployeeBase):
    id: int
    
    model_config = {"from_attributes": True}

# Attendance Schemas
class AttendanceBase(BaseModel):
    employee_id: str = Field(..., min_length=1, description="Employee ID")
    date: datetime.date = Field(..., description="Attendance date")
    status: AttendanceStatus = Field(..., description="Attendance status")
    
    @field_validator('employee_id')
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Employee ID cannot be empty')
        return v.strip()

class AttendanceCreate(AttendanceBase):
    pass

class AttendanceResponse(AttendanceBase):
    id: int
    employee: Optional[EmployeeResponse] = None
    
    model_config = {"from_attributes": True}

class AttendanceWithEmployee(AttendanceResponse):
    employee_name: Optional[str] = None
    employee_department: Optional[str] = None

# Statistics Schema
class DashboardStats(BaseModel):
    total_employees: int
    total_attendance_records: int
    present_today: int
    absent_today: int
