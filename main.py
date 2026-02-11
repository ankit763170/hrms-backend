from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime
import models
import schemas
from database import engine, get_db, init_db

# Initialize database
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="HRMS Lite API",
    description="Lightweight Human Resource Management System",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/")
def read_root():
    return {
        "message": "HRMS Lite API is running",
        "version": "1.0.0",
        "status": "healthy"
    }

# ===== EMPLOYEE ENDPOINTS =====

@app.post("/api/employees", response_model=schemas.EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    """Create a new employee"""
    
    # Check if employee_id already exists
    existing_employee = db.query(models.Employee).filter(
        models.Employee.employee_id == employee.employee_id
    ).first()
    
    if existing_employee:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Employee ID '{employee.employee_id}' already exists"
        )
    
    # Check if email already exists
    existing_email = db.query(models.Employee).filter(
        models.Employee.email == employee.email
    ).first()
    
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{employee.email}' is already registered"
        )
    
    try:
        db_employee = models.Employee(**employee.model_dump())
        db.add(db_employee)
        db.commit()
        db.refresh(db_employee)
        return db_employee
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating employee: {str(e)}"
        )

@app.get("/api/employees", response_model=List[schemas.EmployeeResponse])
def get_all_employees(db: Session = Depends(get_db)):
    """Get all employees"""
    try:
        employees = db.query(models.Employee).all()
        return employees
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching employees: {str(e)}"
        )

@app.get("/api/employees/{employee_id}", response_model=schemas.EmployeeResponse)
def get_employee(employee_id: str, db: Session = Depends(get_db)):
    """Get a specific employee by employee_id"""
    employee = db.query(models.Employee).filter(
        models.Employee.employee_id == employee_id
    ).first()
    
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID '{employee_id}' not found"
        )
    
    return employee

@app.delete("/api/employees/{employee_id}", status_code=status.HTTP_200_OK)
def delete_employee(employee_id: str, db: Session = Depends(get_db)):
    """Delete an employee"""
    employee = db.query(models.Employee).filter(
        models.Employee.employee_id == employee_id
    ).first()
    
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID '{employee_id}' not found"
        )
    
    try:
        db.delete(employee)
        db.commit()
        return {
            "message": f"Employee '{employee.full_name}' deleted successfully",
            "employee_id": employee_id
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting employee: {str(e)}"
        )

# ===== ATTENDANCE ENDPOINTS =====

@app.post("/api/attendance", response_model=schemas.AttendanceResponse, status_code=status.HTTP_201_CREATED)
def mark_attendance(attendance: schemas.AttendanceCreate, db: Session = Depends(get_db)):
    """Mark attendance for an employee"""
    
    # Check if employee exists
    employee = db.query(models.Employee).filter(
        models.Employee.employee_id == attendance.employee_id
    ).first()
    
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID '{attendance.employee_id}' not found"
        )
    
    # Check if attendance already marked for this date
    existing_attendance = db.query(models.Attendance).filter(
        models.Attendance.employee_id == attendance.employee_id,
        models.Attendance.date == attendance.date
    ).first()
    
    if existing_attendance:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Attendance already marked for employee '{attendance.employee_id}' on {attendance.date}"
        )
    
    try:
        # Convert string status to enum
        status_enum = models.AttendanceStatus[attendance.status.value.upper()]
        
        db_attendance = models.Attendance(
            employee_id=attendance.employee_id,
            date=attendance.date,
            status=status_enum
        )
        db.add(db_attendance)
        db.commit()
        db.refresh(db_attendance)
        return db_attendance
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error marking attendance: {str(e)}"
        )

@app.get("/api/attendance", response_model=List[schemas.AttendanceResponse])
def get_all_attendance(
    employee_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db)
):
    """Get all attendance records with optional filters"""
    try:
        query = db.query(models.Attendance)
        
        # Filter by employee_id if provided
        if employee_id:
            query = query.filter(models.Attendance.employee_id == employee_id)
        
        # Filter by date range if provided
        if date_from:
            query = query.filter(models.Attendance.date >= date_from)
        if date_to:
            query = query.filter(models.Attendance.date <= date_to)
        
        attendance_records = query.order_by(models.Attendance.date.desc()).all()
        return attendance_records
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching attendance records: {str(e)}"
        )

@app.get("/api/attendance/employee/{employee_id}", response_model=List[schemas.AttendanceResponse])
def get_employee_attendance(employee_id: str, db: Session = Depends(get_db)):
    """Get all attendance records for a specific employee"""
    
    # Check if employee exists
    employee = db.query(models.Employee).filter(
        models.Employee.employee_id == employee_id
    ).first()
    
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID '{employee_id}' not found"
        )
    
    try:
        attendance_records = db.query(models.Attendance).filter(
            models.Attendance.employee_id == employee_id
        ).order_by(models.Attendance.date.desc()).all()
        
        return attendance_records
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching attendance records: {str(e)}"
        )

@app.get("/api/attendance/stats/{employee_id}")
def get_employee_stats(employee_id: str, db: Session = Depends(get_db)):
    """Get attendance statistics for a specific employee"""
    
    # Check if employee exists
    employee = db.query(models.Employee).filter(
        models.Employee.employee_id == employee_id
    ).first()
    
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID '{employee_id}' not found"
        )
    
    try:
        total_records = db.query(models.Attendance).filter(
            models.Attendance.employee_id == employee_id
        ).count()
        
        present_days = db.query(models.Attendance).filter(
            models.Attendance.employee_id == employee_id,
            models.Attendance.status == models.AttendanceStatus.PRESENT
        ).count()
        
        absent_days = db.query(models.Attendance).filter(
            models.Attendance.employee_id == employee_id,
            models.Attendance.status == models.AttendanceStatus.ABSENT
        ).count()
        
        return {
            "employee_id": employee_id,
            "employee_name": employee.full_name,
            "total_records": total_records,
            "present_days": present_days,
            "absent_days": absent_days,
            "attendance_percentage": round((present_days / total_records * 100), 2) if total_records > 0 else 0
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching statistics: {str(e)}"
        )

# ===== DASHBOARD ENDPOINT =====

@app.get("/api/dashboard", response_model=schemas.DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get dashboard statistics"""
    try:
        total_employees = db.query(models.Employee).count()
        total_attendance = db.query(models.Attendance).count()
        
        today = date.today()
        present_today = db.query(models.Attendance).filter(
            models.Attendance.date == today,
            models.Attendance.status == models.AttendanceStatus.PRESENT
        ).count()
        
        absent_today = db.query(models.Attendance).filter(
            models.Attendance.date == today,
            models.Attendance.status == models.AttendanceStatus.ABSENT
        ).count()
        
        return {
            "total_employees": total_employees,
            "total_attendance_records": total_attendance,
            "present_today": present_today,
            "absent_today": absent_today
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching dashboard stats: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
