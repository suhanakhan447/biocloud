# database.py - FIXED VERSION
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text, Boolean, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
from datetime import datetime
import bcrypt
import os
import atexit

Base = declarative_base()

# ─── Models ────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(200), nullable=False)
    full_name = Column(String(100))
    role = Column(String(20), default='Researcher')
    institution = Column(String(100))
    department = Column(String(100))
    max_sensitivity_allowed = Column(String(20), default='LOW')
    storage_quota_mb = Column(Integer, default=100)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

    def set_password(self, password: str):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password: str) -> bool:
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))


class DNAFile(Base):
    __tablename__ = 'dna_files'

    id = Column(String(32), primary_key=True, default=lambda: f"DNA_{os.urandom(12).hex().upper()}")
    filename = Column(String(200), nullable=False)
    description = Column(Text)
    file_type = Column(String(20))
    sensitivity = Column(String(20), default='MEDIUM')
    organism = Column(String(50), default='Homo sapiens')
    sample_count = Column(Integer, default=1)
    is_public = Column(Boolean, default=False)
    size_bytes = Column(Integer, nullable=False)
    encrypted_path = Column(String(500), nullable=False)
    hash_value = Column(String(64))
    owner_id = Column(Integer, nullable=False)
    owner_name = Column(String(100))
    institution = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)


class AccessLog(Base):
    __tablename__ = 'access_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    username = Column(String(50))
    role = Column(String(20))
    action = Column(String(50), nullable=False)
    file_id = Column(String(32))
    filename = Column(String(200))
    access_granted = Column(Boolean, default=True)
    reason = Column(String(200))
    ip_address = Column(String(45))
    timestamp = Column(DateTime, default=datetime.utcnow)


# ─── Database Setup ────────────────────────────────────────────────────────

engine = create_engine(
    'sqlite:///biocloud.db',
    connect_args={"check_same_thread": False},
    echo=False  # Set to True for SQL logging
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# For app.py to use
Session = SessionLocal

# Create all tables
def init_db():
    print("🔄 Creating database tables...")
    Base.metadata.create_all(engine)
    
    # Initialize with demo users if empty
    session = SessionLocal()
    try:
        if session.query(User).count() == 0:
            print("No users found → creating demo accounts...")

            demo_users = [
                {
                    "username": "admin",
                    "email": "admin@biocloud.local",
                    "full_name": "System Administrator",
                    "role": "Admin",
                    "institution": "BioCloud System",
                    "department": "IT",
                    "max_sensitivity_allowed": "HIGH",
                    "storage_quota_mb": 10000
                },
                {
                    "username": "dr_smith",
                    "email": "smith@hospital.edu",
                    "full_name": "Dr. John Smith",
                    "role": "Clinician",
                    "institution": "City Hospital",
                    "department": "Oncology",
                    "max_sensitivity_allowed": "HIGH",
                    "storage_quota_mb": 5000
                },
                {
                    "username": "researcher_lee",
                    "email": "lee@research.edu",
                    "full_name": "Prof. Sarah Lee",
                    "role": "Researcher",
                    "institution": "Genomics Institute",
                    "department": "Bioinformatics",
                    "max_sensitivity_allowed": "MEDIUM",
                    "storage_quota_mb": 2000
                },
                {
                    "username": "student_john",
                    "email": "john@university.edu",
                    "full_name": "John Doe",
                    "role": "Student",
                    "institution": "University",
                    "department": "Biology",
                    "max_sensitivity_allowed": "LOW",
                    "storage_quota_mb": 500
                },
                {
                    "username": "public_user",
                    "email": "public@example.com",
                    "full_name": "Public User",
                    "role": "Public",
                    "institution": "General Public",
                    "department": "N/A",
                    "max_sensitivity_allowed": "LOW",
                    "storage_quota_mb": 100
                }
            ]

            for user_data in demo_users:
                user = User(**user_data)
                user.set_password("password123")
                session.add(user)

            session.commit()
            print("✅ Database initialized with 5 demo users")
            
        # Ensure directories exist
        os.makedirs("data/encrypted_files", exist_ok=True)
        os.makedirs("data/temp", exist_ok=True)
        os.makedirs("data/temp_downloads", exist_ok=True)

    except Exception as e:
        session.rollback()
        print(f"Error during DB initialization: {e}")
    finally:
        session.close()

# Initialize database on import
init_db()

# Cleanup function
def cleanup():
    print("Cleaning up database connections...")
    engine.dispose()

atexit.register(cleanup)