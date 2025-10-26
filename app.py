from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Depends, Header
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel
import cv2
import numpy as np
from multi_tenant_face_attendance import MultiTenantFaceAttendance
import threading
import time
import asyncio
from typing import Dict, Any, Optional, List
import uvicorn
import os
from datetime import datetime
import dotenv

dotenv.load_dotenv()

API_KEY = os.getenv("API_KEYS").split(",")
API_KEY_NAME = "x-api-key"

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def verify_api_key(api_key: str = Depends(api_key_header)):
    """
    Xác minh API key từ header x-api-key
    """
    if api_key is None:
        raise HTTPException(
            status_code=401,
            detail="API key is missing. Please provide x-api-key in headers."
        )
    
    if api_key not in API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Invalid API key. Access denied."
        )
    
    return api_key


app = FastAPI()

# CORS middleware for mobile apps
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize multi-tenant face system
face_system = MultiTenantFaceAttendance(threshold=0.7)

# Global variables for mobile streaming
tenant_frames = {}  # tenant_id -> current_frame
frame_locks = {}    # tenant_id -> threading.Lock

# Pydantic models
class RegisterRequest(BaseModel):
    name: str
    tenant_id: str

class AttendanceRequest(BaseModel):
    tenant_id: str

class TenantStatsResponse(BaseModel):
    tenant_id: str
    total_employees: int
    total_attendance_records: int
    today_attendance: int
    attendance_rate: float

# Dependency to get tenant_id from header
async def get_tenant_id(x_tenant_id: str = Header(...)) -> str:
    """Extract tenant ID from request header"""
    if not x_tenant_id:
        raise HTTPException(status_code=400, detail="Tenant ID is required in X-Tenant-ID header")
    return x_tenant_id

def get_tenant_lock(tenant_id: str) -> threading.Lock:
    """Get or create a lock for tenant"""
    if tenant_id not in frame_locks:
        frame_locks[tenant_id] = threading.Lock()
    return frame_locks[tenant_id]

def process_frame(image: np.ndarray, tenant_id: str, mode: str = "attendance", name: str = ""):
    """Process frame for specific tenant"""
    try:
        # Flip image if needed
        image = cv2.flip(image, 1)
        
        faces = face_system.detect_faces(image)
        
        for face_data in faces:
            x1, y1, x2, y2 = face_data['box']
            
            if mode == "register":
                cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(image, f"Registering: {name}", 
                           (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            else:
                name, confidence = face_system.recognize_face(tenant_id, image)
                if name != "Unknown":
                    cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(image, f"{name} ({confidence:.2f})", 
                               (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                    
                    # Auto mark attendance if confidence is high
                    if confidence > 0.8:
                        face_system.mark_attendance(tenant_id, name)
                else:
                    cv2.rectangle(image, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(image, "Unknown", 
                               (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
        
        return image
    except Exception as e:
        print(f"Error processing frame for tenant {tenant_id}: {e}")
        return image

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for Docker"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "service": "multi-tenant-face-attendance-system",
        "version": "2.0.0"
    }

# API Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Multi-Tenant Face Attendance System",
    }

@app.post("/api/register")
async def register_face(
    file: UploadFile = File(...),
    name: str = "",
    tenant_id: str = Depends(get_tenant_id),
    api_key: str = Depends(verify_api_key)
):
    """Register a new face for a tenant"""
    try:
        employee_name = name

        if not employee_name or not tenant_id:
            raise HTTPException(status_code=400, detail="Name and Tenant ID are required")
        
        # Read uploaded image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image format")
        
        # Register face
        success = face_system.register_face(tenant_id, employee_name, image)

        if success:
            return {
                "success": True,
                "message": f"Successfully registered {employee_name} for tenant {tenant_id}",
                "tenant_id": tenant_id,
                "name": employee_name
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to register face")
            
    except Exception as e:
        print(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/register-multiple-angles")
async def register_multiple_angles(
    file: UploadFile = File(...),
    name: str = "",
    tenant_id: str = Depends(get_tenant_id),
    api_key: str = Depends(verify_api_key)
):
    """Register multiple angles of a face for better accuracy"""
    try:
        employee_name = name

        if not employee_name or not tenant_id:
            raise HTTPException(status_code=400, detail="Name and Tenant ID are required")
        
        # Read uploaded image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image format")
        
        # Register multiple angles
        result = face_system.register_multiple_angles(tenant_id, employee_name, image)

        if result["success"]:
            return {
                "success": True,
                "message": result["message"],
                "tenant_id": tenant_id,
                "name": employee_name,
                "angles_count": result["angles_count"]
            }
        else:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "message": result["message"],
                    "tenant_id": tenant_id,
                    "name": employee_name,
                    "angles_count": result["angles_count"]
                }
            )
            
    except Exception as e:
        print(f"Multiple angles registration error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/mobile-frame")
async def receive_mobile_frame(
    file: UploadFile = File(...),
    mode: str = "attendance",
    name: str = "",
    tenant_id: str = Depends(get_tenant_id),
    api_key: str = Depends(verify_api_key)
):
    """Receive frame from mobile app for specific tenant"""
    try:
        # Read uploaded image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise HTTPException(status_code=400, detail="Invalid image data")
        
        # Process frame for tenant
        processed_image = process_frame(
            image, 
            tenant_id, 
            mode=mode,
            name=name
        )
        
        # Store frame for tenant
        lock = get_tenant_lock(tenant_id)
        with lock:
            tenant_frames[tenant_id] = processed_image
        
        if mode == "register":
            if name == "":
                raise HTTPException(status_code=400, detail="Name is required for registration")
            
            success = face_system.register_multiple_angles(tenant_id, name, image)
            if success:
                return {
                    "success": True,
                    "message": success['message'],
                    "tenant_id": tenant_id,
                    "angles_count": success['angles_count'],
                }
            else:
                raise HTTPException(status_code=400, detail="Failed to register face")
        
        elif mode == "attendance":
            name, confidence = face_system.recognize_face(tenant_id, image)
            if name != "Unknown" and confidence > 0.8:
                attendance_marked = face_system.mark_attendance(tenant_id, name)
                return {
                    "success": True, 
                    "tenant_id": tenant_id,
                    "recognized": True,
                    "name": name,
                    "confidence": confidence,
                    "attendance_marked": attendance_marked
                }
            else:
                return {
                    "success": True, 
                    "tenant_id": tenant_id,
                    "recognized": False,
                    "name": "Unknown",
                    "confidence": confidence if name != "Unknown" else 0.0,
                    "attendance_marked": False
                }
                    
    except Exception as e:
        print(f"Mobile frame error for tenant {tenant_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/attendance")
async def get_attendance(
    tenant_id: str = Depends(get_tenant_id),
    date: Optional[str] = None,
    api_key: str = Depends(verify_api_key)
):
    """Get attendance records for a tenant"""
    try:
        records = face_system.get_tenant_attendance(tenant_id, date)
        return {
            "success": True,
            "tenant_id": tenant_id,
            "date": date or "all",
            "records": records,
            "count": len(records)
        }
    except Exception as e:
        print(f"Attendance error for tenant {tenant_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/employees")
async def get_employees(tenant_id: str = Depends(get_tenant_id), api_key: str = Depends(verify_api_key)):
    """Get list of employees for a tenant"""
    try:
        employees = face_system.get_tenant_employees(tenant_id)
        return {
            "success": True,
            "tenant_id": tenant_id,
            "employees": employees,
            "count": len(employees)
        }
    except Exception as e:
        print(f"Employees error for tenant {tenant_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/employees/{employee_name}")
async def delete_employee(
    employee_name: str,
    tenant_id: str = Depends(get_tenant_id),
    api_key: str = Depends(verify_api_key)
):
    """Delete an employee from tenant"""
    try:
        success = face_system.delete_employee(tenant_id, employee_name)
        if success:
            return {
                "success": True,
                "message": f"Deleted {employee_name} from tenant {tenant_id}",
                "tenant_id": tenant_id,
                "employee": employee_name
            }
        else:
            raise HTTPException(status_code=404, detail="Employee not found")
    except Exception as e:
        print(f"Delete employee error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats", response_model=TenantStatsResponse)
async def get_tenant_stats(tenant_id: str = Depends(get_tenant_id), api_key: str = Depends(verify_api_key)):
    """Get statistics for a tenant"""
    try:
        stats = face_system.get_tenant_stats(tenant_id)
        return TenantStatsResponse(
            tenant_id=tenant_id,
            total_employees=stats.get('total_employees', 0),
            total_attendance_records=stats.get('total_attendance_records', 0),
            today_attendance=stats.get('today_attendance', 0),
            attendance_rate=stats.get('attendance_rate', 0.0)
        )
    except Exception as e:
        print(f"Stats error for tenant {tenant_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
