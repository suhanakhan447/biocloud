import os
import sqlite3

print("🔧 Quick Fix: Creating working database...")

# 1. Delete old database
if os.path.exists("biocloud.db"):
    os.remove("biocloud.db")
    print("🗑️ Old database deleted")

# 2. Create fresh SQLite database
conn = sqlite3.connect('biocloud.db')
cursor = conn.cursor()

# 3. Create tables with ONLY fields that are actually used
cursor.execute('''
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT,
    role TEXT NOT NULL,
    institution TEXT,
    department TEXT,
    max_sensitivity_allowed TEXT DEFAULT 'LOW',
    storage_quota_mb INTEGER DEFAULT 100,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

cursor.execute('''
CREATE TABLE dna_files (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    description TEXT,
    file_type TEXT,
    sensitivity TEXT DEFAULT 'MEDIUM',
    organism TEXT DEFAULT 'Homo sapiens',
    sample_count INTEGER DEFAULT 1,
    is_public BOOLEAN DEFAULT 0,
    size_bytes INTEGER,
    encrypted_path TEXT,
    hash_value TEXT,
    owner_id INTEGER NOT NULL,
    owner_name TEXT,
    institution TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users (id)
)
''')

cursor.execute('''
CREATE TABLE access_logs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    username TEXT,
    role TEXT,
    action TEXT,
    file_id TEXT,
    filename TEXT,
    access_granted BOOLEAN,
    reason TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
''')

# 4. Insert users
import bcrypt

users = [
    ('admin', 'admin@biocloud.local', bcrypt.hashpw(b'password123', bcrypt.gensalt()).decode(), 
     'System Admin', 'Admin', 'BioCloud', 'IT', 'HIGH', 10000),
    ('dr_smith', 'smith@hospital.edu', bcrypt.hashpw(b'password123', bcrypt.gensalt()).decode(), 
     'Dr. John Smith', 'Clinician', 'City Hospital', 'Oncology', 'HIGH', 5000),
    ('researcher_lee', 'lee@research.edu', bcrypt.hashpw(b'password123', bcrypt.gensalt()).decode(), 
     'Prof. Sarah Lee', 'Researcher', 'Genomics Institute', 'Bioinformatics', 'MEDIUM', 2000),
    ('student_john', 'john@university.edu', bcrypt.hashpw(b'password123', bcrypt.gensalt()).decode(), 
     'John Doe', 'Student', 'University', 'Biology', 'LOW', 500),
    ('public_user', 'public@example.com', bcrypt.hashpw(b'password123', bcrypt.gensalt()).decode(), 
     'Public User', 'Public', 'General Public', 'N/A', 'LOW', 100)
]

cursor.executemany('''
INSERT INTO users (username, email, password_hash, full_name, role, institution, department, max_sensitivity_allowed, storage_quota_mb)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
''', users)

conn.commit()
conn.close()

# 5. Create directories
os.makedirs("data/encrypted_files", exist_ok=True)
os.makedirs("data/temp", exist_ok=True)
os.makedirs("data/temp_downloads", exist_ok=True)
os.makedirs("samples", exist_ok=True)

# 6. Create sample file
with open("samples/test.fasta", "w") as f:
    f.write("""">sample_001|test|demo
ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG
GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA""")

print("✅ Database created!")
print("✅ Directories created!")
print("✅ Sample file: samples/test.fasta")
print("\n🎯 Now run: streamlit run app.py")
print("\nLogin with any user:")
print("  👑 Admin: admin / password123")
print("  🏥 Clinician: dr_smith / password123")
print("  🔬 Researcher: researcher_lee / password123")
print("  🎓 Student: student_john / password123")
print("  👤 Public: public_user / password123")