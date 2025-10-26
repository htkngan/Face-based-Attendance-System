import os
import pickle
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import cv2
import insightface
from pathlib import Path

class MultiTenantFaceAttendance:
    def __init__(self, model_name='buffalo_l', threshold: float = 0.4):
        """
        Multi-tenant face attendance system using InsightFace
        
        Args:
            model_name: InsightFace model name ('buffalo_l', 'buffalo_m', 'buffalo_s')
            threshold: Similarity threshold for face recognition
        """
        self.threshold = threshold
        self.model_name = model_name
        
        # Initialize InsightFace
        print(f"Đang khởi tạo InsightFace model: {model_name}...")
        self.app = insightface.app.FaceAnalysis(name=model_name)
        self.app.prepare(ctx_id=0, det_size=(640, 640))
        print("InsightFace đã sẵn sàng!")
        
        # Tenant data storage
        self.tenants_dir = Path("tenants")
        self.tenants_dir.mkdir(exist_ok=True)
        
        # In-memory cache for tenant data
        self.tenant_cache = {}
    
    def _get_tenant_dir(self, tenant_id: str) -> Path:
        """Get tenant directory path"""
        tenant_dir = self.tenants_dir / tenant_id
        tenant_dir.mkdir(exist_ok=True)
        return tenant_dir
    
    def _get_tenant_database_path(self, tenant_id: str) -> Path:
        """Get tenant database file path"""
        return self._get_tenant_dir(tenant_id) / "database.pkl"
    
    def _get_tenant_attendance_path(self, tenant_id: str) -> Path:
        """Get tenant attendance CSV file path"""
        return self._get_tenant_dir(tenant_id) / "attendance.csv"
    
    def _load_tenant_database(self, tenant_id: str) -> Dict:
        """Load tenant face database"""
        if tenant_id in self.tenant_cache:
            return self.tenant_cache[tenant_id]
        
        db_path = self._get_tenant_database_path(tenant_id)
        
        if db_path.exists():
            with open(db_path, 'rb') as f:
                database = pickle.load(f)
        else:
            database = {}
        
        self.tenant_cache[tenant_id] = database
        return database
    
    def _save_tenant_database(self, tenant_id: str, database: Dict):
        """Save tenant face database"""
        db_path = self._get_tenant_database_path(tenant_id)
        
        with open(db_path, 'wb') as f:
            pickle.dump(database, f)
        
        # Update cache
        self.tenant_cache[tenant_id] = database

    def detect_faces(self, image: np.ndarray) -> List[Dict]:
        """
        Detect faces in image using InsightFace
        
        Args:
            image: Input image as numpy array
            
        Returns:
            List of face data dictionaries
        """
        faces = []
        
        try:
            # InsightFace analysis
            face_results = self.app.get(image)
            
            for face in face_results:
                bbox = face.bbox.astype(int)
                x1, y1, x2, y2 = bbox
                
                # Ensure coordinates are within image bounds
                h, w = image.shape[:2]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)
                
                if x2 > x1 and y2 > y1:
                    face_crop = image[y1:y2, x1:x2]
                    
                    faces.append({
                        'box': [x1, y1, x2, y2],
                        'face': face_crop,
                        'confidence': face.det_score,
                        'embedding': face.embedding  # InsightFace provides embedding directly
                    })
        
        except Exception as e:
            print(f"Error detecting faces: {e}")
        
        return faces

    def get_face_embedding(self, image: np.ndarray) -> np.ndarray:
        """
        Get face embedding using InsightFace
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Face embedding vector
        """
        try:
            # InsightFace analysis
            faces = self.app.get(image)
            
            if len(faces) > 0:
                # Get the largest face (by bounding box area)
                largest_face = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]) * (x.bbox[3] - x.bbox[1]))
                return largest_face.embedding
            
        except Exception as e:
            print(f"Error getting face embedding: {e}")
        
        return None
    
    def register_face(self, tenant_id: str, name: str, image: np.ndarray) -> bool:
        """
        Register a new face for a tenant
        
        Args:
            tenant_id: Tenant identifier
            name: Person's name
            image: Image containing the face
            
        Returns:
            True if registration successful, False otherwise
        """
        try:
            # Load tenant database
            database = self._load_tenant_database(tenant_id)
            
            # Detect faces in image
            faces = self.detect_faces(image)
            
            if not faces:
                return False
            
            # Use the first detected face
            face_data = faces[0]
            embedding = face_data['embedding']  # InsightFace provides embedding directly
            
            if embedding is not None:
                # Store in database
                if name not in database:
                    database[name] = []
                
                database[name].append({
                    'embedding': embedding,
                    'timestamp': datetime.now().isoformat(),
                    'confidence': face_data['confidence']
                })
                
                # Save database
                self._save_tenant_database(tenant_id, database)
                
                print(f"Registered {name} for tenant {tenant_id}")
                return True
                
        except Exception as e:
            print(f"Error registering face: {e}")
        
        return False
    
    def register_multiple_angles(self, tenant_id: str, name: str, image: np.ndarray) -> Dict:
        """
        Register multiple angles of a face for better recognition accuracy
        
        Args:
            tenant_id: Tenant identifier
            name: Person's name
            image: Image containing the face
            
        Returns:
            Dictionary with success status, message and angles count
        """
        try:
            # Load tenant database
            database = self._load_tenant_database(tenant_id)
            
            # Detect faces in image
            faces = self.detect_faces(image)
            
            if not faces:
                return {
                    "success": False,
                    "message": "Không thể phát hiện khuôn mặt để đăng ký",
                    "angles_count": 0
                }
            
            # Use the first detected face
            face_data = faces[0]
            embedding = face_data['embedding']  # InsightFace provides embedding directly
            
            if embedding is not None:
                # Initialize person in database if not exists
                if name not in database:
                    database[name] = []
                
                # Add new embedding with timestamp
                timestamp = datetime.now().isoformat()
                database[name].append({
                    'embedding': embedding,
                    'timestamp': timestamp,
                    'confidence': face_data['confidence']
                })
                
                # Save database
                self._save_tenant_database(tenant_id, database)
                
                angles_count = len(database[name])
                print(f"Registered angle {angles_count} for {name} in tenant {tenant_id}")
                
                return {
                    "success": True,
                    "message": f"Đã đăng ký góc độ {angles_count} cho {name}",
                    "angles_count": angles_count
                }
            else:
                return {
                    "success": False,
                    "message": "Không thể trích xuất đặc trưng khuôn mặt",
                    "angles_count": 0
                }
                
        except Exception as e:
            print(f"Error registering multiple angles: {e}")
            return {
                "success": False,
                "message": f"Lỗi đăng ký: {str(e)}",
                "angles_count": 0
            }

    def recognize_face(self, tenant_id: str, image: np.ndarray) -> Tuple[str, float]:
        """
        Recognize face in image for a specific tenant
        
        Args:
            tenant_id: Tenant identifier
            image: Input image
            
        Returns:
            Tuple of (name, confidence)
        """
        try:
            # Load tenant database
            database = self._load_tenant_database(tenant_id)
            
            if not database:
                return "Unknown", 0.0
            
            # Detect faces
            faces = self.detect_faces(image)
            
            if not faces:
                return "Unknown", 0.0
            
            # Use the first detected face
            face_data = faces[0]
            embedding = face_data['embedding']  # InsightFace provides embedding directly
            
            if embedding is None:
                return "Unknown", 0.0
            
            best_match = "Unknown"
            best_distance = float('inf')
            
            # Compare with all registered faces
            for name, stored_embeddings in database.items():
                for stored_data in stored_embeddings:
                    # Handle both old format (direct embedding) and new format (dict with embedding)
                    if isinstance(stored_data, dict):
                        stored_embedding = stored_data['embedding']
                    else:
                        stored_embedding = stored_data
                    
                    # Calculate cosine similarity
                    similarity = np.dot(embedding, stored_embedding) / (
                        np.linalg.norm(embedding) * np.linalg.norm(stored_embedding)
                    )
                    
                    distance = 1 - similarity
                    
                    if distance < best_distance:
                        best_distance = distance
                        best_match = name
            
            # Check if best match meets threshold
            if best_distance < self.threshold:
                confidence = 1 - best_distance
                return best_match, confidence
            
        except Exception as e:
            print(f"Error recognizing face: {e}")
        
        return "Unknown", 0.0
    
    def get_tenant_attendance(self, tenant_id: str, date: Optional[str] = None) -> List[Dict]:
        """
        Get attendance records for a tenant
        
        Args:
            tenant_id: Tenant identifier
            date: Optional date filter (YYYY-MM-DD)
            
        Returns:
            List of attendance records
        """
        try:
            attendance_path = self._get_tenant_attendance_path(tenant_id)
            
            if not attendance_path.exists():
                return []
            
            df = pd.read_csv(attendance_path)
            
            if date:
                df = df[df['Date'] == date]
            
            return df.to_dict('records')
            
        except Exception as e:
            print(f"Error getting attendance: {e}")
            return []
    
    def get_tenant_employees(self, tenant_id: str) -> List[str]:
        """
        Get list of registered employees for a tenant
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            List of employee names
        """
        database = self._load_tenant_database(tenant_id)
        return list(database.keys())
    
    def delete_employee(self, tenant_id: str, name: str) -> bool:
        """
        Delete an employee from tenant database
        
        Args:
            tenant_id: Tenant identifier
            name: Employee name to delete
            
        Returns:
            True if deleted successfully
        """
        try:
            database = self._load_tenant_database(tenant_id)
            
            if name in database:
                del database[name]
                self._save_tenant_database(tenant_id, database)
                print(f"Deleted {name} from tenant {tenant_id}")
                return True
            
        except Exception as e:
            print(f"Error deleting employee: {e}")
        
        return False
    
    def get_tenant_stats(self, tenant_id: str) -> Dict:
        """
        Get statistics for a tenant
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            Dictionary with tenant statistics
        """
        try:
            database = self._load_tenant_database(tenant_id)
            attendance_records = self.get_tenant_attendance(tenant_id)
            
            today = datetime.now().strftime('%Y-%m-%d')
            today_attendance = self.get_tenant_attendance(tenant_id, today)
            
            return {
                'total_employees': len(database),
                'total_attendance_records': len(attendance_records),
                'today_attendance': len(today_attendance),
                'attendance_rate': len(today_attendance) / len(database) * 100 if database else 0
            }
            
        except Exception as e:
            print(f"Error getting tenant stats: {e}")
            return {
                'total_employees': 0,
                'total_attendance_records': 0,
                'today_attendance': 0,
                'attendance_rate': 0
            }
    
    def get_person_angles_info(self, tenant_id: str, name: str) -> Dict:
        """
        Get information about registered angles for a person
        
        Args:
            tenant_id: Tenant identifier
            name: Person's name
            
        Returns:
            Dictionary with person's angle information
        """
        try:
            database = self._load_tenant_database(tenant_id)
            
            if name not in database:
                return {
                    "found": False,
                    "name": name,
                    "angles_count": 0,
                    "angles": []
                }
            
            person_data = database[name]
            angles_info = []
            
            for i, data in enumerate(person_data):
                if isinstance(data, dict):
                    angles_info.append({
                        "angle_id": i + 1,
                        "timestamp": data.get('timestamp', 'No timestamp'),
                        "confidence": data.get('confidence', 'No confidence')
                    })
                else:
                    angles_info.append({
                        "angle_id": i + 1,
                        "timestamp": "Old format - no timestamp",
                        "confidence": "Old format - no confidence"
                    })
            
            return {
                "found": True,
                "name": name,
                "angles_count": len(person_data),
                "angles": angles_info
            }
            
        except Exception as e:
            print(f"Error getting person angles info: {e}")
            return {
                "found": False,
                "name": name,
                "angles_count": 0,
                "angles": [],
                "error": str(e)
            }
        
    def mark_attendance(self, tenant_id: str, name: str) -> bool:
        """
        Mark attendance for a person in a tenant
        
        Args:
            tenant_id: Tenant identifier
            name: Person's name
            
        Returns:
            True if attendance marked successfully
        """
        try:
            attendance_path = self._get_tenant_attendance_path(tenant_id)
            
            # Create attendance record
            current_time = datetime.now()
            
            # Load existing attendance or create new
            if attendance_path.exists():
                df = pd.read_csv(attendance_path)
            else:
                df = pd.DataFrame(columns=['Name', 'Date', 'Time', 'Status'])
            
            # Check if already marked today
            today = current_time.strftime('%Y-%m-%d')
            existing_record = df[
                (df['Name'] == name) & 
                (df['Date'] == today)
            ]
            
            if existing_record.empty:
                # Add new attendance record
                new_record = pd.DataFrame({
                    'Name': [name],
                    'Date': [today],
                    'Time': [current_time.strftime('%H:%M:%S')],
                    'Status': ['Present']
                })
                
                df = pd.concat([df, new_record], ignore_index=True)
                df.to_csv(attendance_path, index=False)
                
                print(f"Attendance marked for {name} in tenant {tenant_id}")
                return True
            else:
                print(f"Attendance already marked for {name} today in tenant {tenant_id}")
                return False
                
        except Exception as e:
            print(f"Error marking attendance: {e}")
        
        return False
