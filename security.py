# security.py
from database import SessionLocal, DNAFile, AccessLog
from datetime import datetime
import os

class SecurityManager:
    @staticmethod
    def get_accessible_files(user_id):
        """Get all files accessible to a user"""
        session = SessionLocal()
        try:
            # Get all public files + files owned by the user
            files = session.query(DNAFile).filter(
                (DNAFile.is_public == True) | (DNAFile.owner_id == user_id)
            ).all()
            return files
        finally:
            session.close()
    
    @staticmethod
    def can_access_file(user_id, file_id, action):
        """Check if user can access a specific file"""
        session = SessionLocal()
        try:
            file = session.query(DNAFile).filter_by(id=file_id).first()
            
            if not file:
                return False, "File not found"
            
            # Check if user is owner
            if file.owner_id == user_id:
                return True, "Owner access granted"
            
            # Check if file is public
            if file.is_public:
                return True, "Public file access"
            
            # Check role-based access (simplified for now)
            # In a real app, you'd check user's role and file sensitivity
            return False, "Access denied: File is not public and you are not the owner"
            
        finally:
            session.close()
    
    @staticmethod
    def log_access(user_id, file_id, action, granted, reason):
        """Log access attempt"""
        session = SessionLocal()
        try:
            # Get file info
            file = None
            filename = None
            if file_id:
                file = session.query(DNAFile).filter_by(id=file_id).first()
                if file:
                    filename = file.filename
            
            # Get user info
            from database import User
            user = session.query(User).filter_by(id=user_id).first()
            
            log = AccessLog(
                user_id=user_id,
                username=user.username if user else "unknown",
                role=user.role if user else "unknown",
                action=action,
                file_id=file_id,
                filename=filename,
                access_granted=granted,
                reason=reason,
                ip_address="127.0.0.1",
                timestamp=datetime.utcnow()
            )
            session.add(log)
            session.commit()
            
        finally:
            session.close()
    
    @staticmethod
    def check_storage_quota(user_id, new_file_size):
        """Check if user has enough storage quota"""
        session = SessionLocal()
        try:
            # Get user
            from database import User
            user = session.query(User).filter_by(id=user_id).first()
            
            if not user:
                return False, "User not found"
            
            # Calculate current usage
            total_used = session.query(DNAFile.size_bytes)\
                .filter(DNAFile.owner_id == user_id)\
                .all()
            current_usage = sum([size[0] for size in total_used])
            
            # Check if adding new file would exceed quota
            quota_bytes = user.storage_quota_mb * 1024 * 1024
            
            if current_usage + new_file_size > quota_bytes:
                available_mb = (quota_bytes - current_usage) / (1024 * 1024)
                return False, f"Storage quota exceeded. Available: {available_mb:.1f}MB"
            
            return True, "Quota check passed"
            
        finally:
            session.close()