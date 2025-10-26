# Multi-Tenant Face Attendance System

Hệ thống chấm công nhận diện khuôn mặt đa tenant sử dụng InsightFace, FastAPI và Docker.

## 📋 Tính năng chính

- ✅ Nhận diện khuôn mặt sử dụng InsightFace (buffalo_l model)
- ✅ Hỗ trợ đa tenant với isolation hoàn toàn
- ✅ Đăng ký khuôn mặt từ nhiều góc độ (multi-angle registration)
- ✅ Chấm công tự động (confidence > 0.7) và thủ công
- ✅ API RESTful cho mobile/web integration
- ✅ Mobile frame processing với real-time recognition
- ✅ Thống kê chi tiết theo tenant
- ✅ Quản lý nhân viên (CRUD operations)
- ✅ File storage với pickle và CSV backup

## � Khởi chạy hệ thống

### Yêu cầu hệ thống
- Docker & Docker Compose
- Python 3.10+
- CUDA (optional, for better performance)

### Chạy với Docker
```bash
# Build và chạy
docker-compose up --build

# Chạy staging mode
docker-compose -f docker-compose.stg.yml up --build

# Health check
curl http://localhost:8000/health
```

### Chạy development mode
```bash
# Cài đặt dependencies
pip install -r requirements.txt

# Chạy server
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

## 📝 API Documentation

### Authentication
- **Bắt buộc**: Header `X-Tenant-ID` cho tất cả API (trừ health check)
- **Validation**: Tenant ID được validate trong mỗi request
- **Isolation**: Dữ liệu hoàn toàn tách biệt giữa các tenant

### Core Endpoints

#### Health Check
```bash
GET /health
# Response: {"status": "healthy", "service": "multi-tenant-face-attendance-system", "version": "2.0.0"}
```

#### Root Info
```bash
GET /
# Response: {"message": "Multi-Tenant Face Attendance System"}
```

### Employee Management

#### 1. Đăng ký nhân viên (single angle)
```bash
POST /api/register
Headers:
  X-Tenant-ID: company_001
  Content-Type: multipart/form-data
Body:
  name: "Nguyen Van A"
  file: [face_image.jpg]

# Response:
{
  "success": true,
  "message": "Successfully registered Nguyen Van A for tenant company_001",
  "tenant_id": "company_001",
  "name": "Nguyen Van A"
}
```

#### 2. Đăng ký với nhiều góc độ (recommended)
```bash
POST /api/register-multiple-angles
Headers:
  X-Tenant-ID: company_001
  Content-Type: multipart/form-data
Body:
  name: "Tran Thi B"
  file: [face_image.jpg]

# Response:
{
  "success": true,
  "message": "Registered multiple angles for better accuracy",
  "tenant_id": "company_001",
  "name": "Tran Thi B",
  "angles_count": 3
}
```

#### 3. Xem danh sách nhân viên
```bash
GET /api/employees
Headers:
  X-Tenant-ID: company_001

# Response:
{
  "success": true,
  "tenant_id": "company_001",
  "employees": ["Nguyen Van A", "Tran Thi B"],
  "count": 2
}
```

#### 4. Xóa nhân viên
```bash
DELETE /api/employees/{employee_name}
Headers:
  X-Tenant-ID: company_001

# Response:
{
  "success": true,
  "message": "Deleted Nguyen Van A from tenant company_001",
  "tenant_id": "company_001",
  "employee": "Nguyen Van A"
}
```

### Attendance Management

#### 1. Mobile frame processing (Real-time recognition)
```bash
POST /api/mobile-frame
Headers:
  X-Tenant-ID: company_001
  Content-Type: multipart/form-data
Body:
  file: [camera_frame.jpg]
  mode: "attendance"  # hoặc "register"
  name: ""  # bắt buộc nếu mode="register"

# Response (attendance mode):
{
  "success": true,
  "tenant_id": "company_001",
  "recognized": true,
  "name": "Nguyen Van A",
  "confidence": 0.92,
  "attendance_marked": true
}

# Response (không nhận diện được):
{
  "success": true,
  "tenant_id": "company_001", 
  "recognized": false,
  "name": "Unknown",
  "confidence": 0.0,
  "attendance_marked": false
}
```

#### 2. Xem bản ghi chấm công
```bash
# Tất cả bản ghi
GET /api/attendance
Headers:
  X-Tenant-ID: company_001

# Bản ghi theo ngày
GET /api/attendance?date=2024-01-15
Headers:
  X-Tenant-ID: company_001

# Response:
{
  "success": true,
  "tenant_id": "company_001",
  "date": "2024-01-15",
  "records": [
    {
      "name": "Nguyen Van A",
      "date": "2024-01-15",
      "time": "08:30:00",
      "timestamp": "2024-01-15 08:30:00"
    }
  ],
  "count": 1
}
```

#### 3. Xem thống kê tổng quan
```bash
GET /api/stats
Headers:
  X-Tenant-ID: company_001

# Response:
{
  "tenant_id": "company_001",
  "total_employees": 5,
  "total_attendance_records": 25,
  "today_attendance": 3,
  "attendance_rate": 0.6
}
```

## � Mobile App Integration

### 1. Camera Frame Processing
```javascript
// JavaScript example - Real-time camera processing
const processFrame = async (imageFile, tenantId, mode = 'attendance') => {
  const formData = new FormData();
  formData.append('file', imageFile);
  formData.append('mode', mode);
  if (mode === 'register') {
    formData.append('name', employeeName);
  }

  const response = await fetch('http://localhost:8000/api/mobile-frame', {
    method: 'POST',
    headers: {
      'X-Tenant-ID': tenantId
    },
    body: formData
  });
  
  return response.json();
};

// Usage
const result = await processFrame(cameraImageFile, 'company_001', 'attendance');
console.log(result.recognized, result.name, result.confidence);
```

## � Multi-Tenant Usage Examples

### Công ty ABC (Tenant: company_abc)
```bash
# Đăng ký nhân viên
curl -X POST "http://localhost:8000/api/mobile-frame" \
  -H "X-Tenant-ID: company_abc" \
  -F "name=John Doe" \
  -F "file=@john_photo.jpg" \
  -F "mode=register" 


# Xem thống kê
curl -X GET "http://localhost:8000/api/stats" \
  -H "X-Tenant-ID: company_abc"
```

# Xem danh sách nhân viên
curl -X GET "http://localhost:8000/api/employees" \
  -H "X-Tenant-ID: company_xyz"

# Xem attendance records
curl -X GET "http://localhost:8000/api/attendance?date=2024-01-15" \
  -H "X-Tenant-ID: company_xyz"
```

## 🔍 Testing với Postman

### Environment Setup
1. Tạo environment với variables:
   - `base_url`: http://localhost:8000
   - `tenant_id`: company_001

2. Set pre-request script cho collection:
```javascript
pm.request.headers.add({
  key: 'X-Tenant-ID',
  value: pm.environment.get('tenant_id')
});
```

### Test Scenarios

#### Scenario 1: Employee Onboarding
1. Health check → 200 OK
2. Register employee (multiple angles) → 200 OK
3. Get employees → 200 OK, employees list
4. Get stats → 200 OK, total_employees updated

#### Scenario 2: Daily Attendance
1. Mobile frame processing → 200 OK
2. Get today attendance → 200 OK, records exist
3. Get stats → 200 OK, today_attendance > 0

#### Scenario 3: Management Operations
1. Get employee list → 200 OK
2. Delete employee → 200 OK
3. Get employees → 200 OK, employee removed
4. Get stats → 200 OK, counts updated

## 📊 API Response Examples

### Employee Registration (Multiple Angles)
```json
{
  "success": true,
  "message": "Successfully registered multiple angles. Total: 3 angles for better accuracy",
  "tenant_id": "company_001",
  "name": "Nguyen Van A",
  "angles_count": 3
}
```

### Mobile Frame Processing (Recognition Success)
```json
{
  "success": true,
  "tenant_id": "company_001",
  "recognized": true,
  "name": "Nguyen Van A",
  "confidence": 0.92,
  "attendance_marked": true
}
```

### Mobile Frame Processing (No Recognition)
```json
{
  "success": true,
  "tenant_id": "company_001",
  "recognized": false,
  "name": "Unknown",
  "confidence": 0.0,
  "attendance_marked": false
}
```

### Tenant Statistics
```json
{
  "tenant_id": "company_001",
  "total_employees": 5,
  "total_attendance_records": 25,
  "today_attendance": 3,
  "attendance_rate": 0.6
}
```

### Employee List
```json
{
  "success": true,
  "tenant_id": "company_001",
  "employees": ["Nguyen Van A", "Tran Thi B", "Le Van C"],
  "count": 3
}
```

### Attendance Records
```json
{
  "success": true,
  "tenant_id": "company_001",
  "date": "2024-01-15",
  "records": [
    {
      "name": "Nguyen Van A",
      "date": "2024-01-15",
      "time": "08:30:00",
      "timestamp": "2024-01-15 08:30:00"
    },
    {
      "name": "Tran Thi B",
      "date": "2024-01-15", 
      "time": "09:15:00",
      "timestamp": "2024-01-15 09:15:00"
    }
  ],
  "count": 2
}
```

## ⚠️ Lưu ý quan trọng

### Technology Stack
- **Face Recognition**: InsightFace (buffalo_l model)
- **Backend**: FastAPI with uvicorn
- **Database**: Pickle files + CSV backup (file-based)
- **Image Processing**: OpenCV + numpy
- **Containerization**: Docker + Docker Compose

### Security & Authentication
- **Required Header**: `X-Tenant-ID` cho tất cả API (trừ health check)
- **Tenant Isolation**: Hoàn toàn tách biệt dữ liệu giữa các tenant
- **File Storage**: Mỗi tenant có thư mục riêng

### Performance & Accuracy
- **Auto Attendance**: Tự động chấm công khi confidence > 0.8
- **Recognition Threshold**: Default 0.7 (có thể điều chỉnh)
- **Multi-angle Registration**: Khuyến khích sử dụng để tăng độ chính xác
- **Face Detection**: Hỗ trợ multiple faces trong 1 frame

### Error Handling
- **400 Bad Request**: Thiếu tenant ID, file không hợp lệ, tham số sai
- **404 Not Found**: Employee không tồn tại, tenant không tìm thấy
- **500 Internal Server Error**: Lỗi xử lý model, database, file I/O

## 🐳 Docker Configuration

### Development
```yaml
# docker-compose.stg.yml
services:
  face-attendance-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENV=staging
      - DEBUG=1
    volumes:
      - ./tenants:/app/tenants
      - ./databases:/app/databases
    command: uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Production
```yaml
# docker-compose.yml  
services:
  face-attendance-api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENV=production
      - DEBUG=0
    volumes:
      - ./tenants:/app/tenants
      - ./databases:/app/databases
    command: uvicorn app:app --workers 4 --host 0.0.0.0 --port 8000
```

### Dockerfile Highlights
```dockerfile
FROM python:3.10-slim
# System dependencies for OpenCV and InsightFace
RUN apt-get update && apt-get install -y \
    libglib2.0-0 libsm6 libxext6 libxrender-dev \
    libgomp1 libgtk-3-0 ffmpeg build-essential

# Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App setup
WORKDIR /app
COPY . .
EXPOSE 8000
```

## 📁 Cấu trúc dữ liệu và lưu trữ

### File-based Storage System
```
tenants/                                 # Root tenant data directory
├── company_001/                         # Tenant 1 data
│   ├── database.pkl                     # Face encodings database (pickle)
│   └── attendance.csv                   # Attendance records (CSV backup)
├── company_abc/                         # Tenant 2 data  
│   ├── database.pkl
│   └── attendance.csv
└── company_xyz/                         # Tenant 3 data
    ├── database.pkl
    └── attendance.csv
```

### Database.pkl Structure
```python
# Pickle file chứa dictionary:
{
    "employee_name_1": [
        face_encoding_array_1,    # 512-dimensional vector
        face_encoding_array_2,    # Multiple angles for better accuracy
        face_encoding_array_3
    ],
    "employee_name_2": [
        face_encoding_array_1,
        face_encoding_array_2
    ]
}
```

### Attendance.csv Structure  
```csv
name,date,time,timestamp
Nguyen Van A,2024-01-15,08:30:00,2024-01-15 08:30:00
Tran Thi B,2024-01-15,09:15:00,2024-01-15 09:15:00
Nguyen Van A,2024-01-16,08:45:00,2024-01-16 08:45:00
```

### Docker Volume Mapping
```yaml
volumes:
  - ./tenants:/app/tenants        # Host ./tenants → Container /app/tenants
  - ./databases:/app/databases    # Host ./databases → Container /app/databases
```

## 🔍 Data Management & Debugging

### Kiểm tra dữ liệu
```bash
# Xem file structure trên host
ls -la ./tenants/
ls -la ./tenants/company_001/

# Trong Docker container
docker exec -it <container_name> ls -la /app/tenants/
docker exec -it <container_name> ls -la /app/tenants/company_001/
```

### Kiểm tra Face Encodings
```python
import pickle
import numpy as np

# Load face database
with open('./tenants/company_001/database.pkl', 'rb') as f:
    database = pickle.load(f)
    
print("Employees:", list(database.keys()))
for name, encodings in database.items():
    print(f"{name}: {len(encodings)} face encodings")
    print(f"Encoding shape: {encodings[0].shape}")  # Should be (512,)
```

### Kiểm tra Attendance Records
```python
import pandas as pd

# Load attendance CSV
df = pd.read_csv('./tenants/company_001/attendance.csv')
print(f"Total records: {len(df)}")
print(df.head())
print(df.groupby('name').size())
```

### Reset Tenant Data
```bash
# Xóa tất cả data
rm -rf ./tenants/*

# Xóa data của tenant cụ thể
rm -rf ./tenants/company_001/

# Restart container để tạo lại cấu trúc
docker-compose restart
```

## 🤝 Support

Nếu gặp vấn đề:
1. Kiểm tra logs: `docker-compose logs face-attendance-api`
2. Kiểm tra data directories: `ls -la ./databases/ ./tenants/`
3. Restart services: `docker-compose restart`
4. Health check: `curl http://localhost:8000/health`
5. Test video stream: `curl http://localhost:8000/api/video-stream/company_001`