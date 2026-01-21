# debug_upload.py
import sys
import os
sys.path.append('.')  # Add current directory to path

from database import SessionLocal, init_db, DNAFile
from encryption import encryptor
import hashlib
import secrets
from datetime import datetime

def generate_file_id(filename, user_id):
    """Generate unique file ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    hash_input = f"{filename}_{user_id}_{timestamp}_{secrets.token_hex(4)}"
    return f"FILE_{hashlib.sha256(hash_input.encode()).hexdigest()[:12].upper()}"

def test_upload_mechanism():
    """Test if upload mechanism works"""
    print("🔧 Testing upload mechanism...")
    
    # Initialize database
    init_db()
    
    # Create test directories
    os.makedirs("data/encrypted_files", exist_ok=True)
    os.makedirs("data/temp", exist_ok=True)
    
    # Create a test file
    test_content = b"This is a test file for debugging upload."
    test_file_path = "data/temp/test_upload.txt"
    
    with open(test_file_path, "wb") as f:
        f.write(test_content)
    
    # Test encryption
    encrypted_path = "data/encrypted_files/test_upload.enc"
    encryption_result = encryptor.encrypt_file(test_file_path, encrypted_path)
    
    print(f"Encryption result: {encryption_result}")
    
    if encryption_result.get('success', False):
        # Test database insertion
        session = SessionLocal()
        try:
            test_file = DNAFile(
                id=generate_file_id("test_upload.txt", 1),
                filename="test_upload.txt",
                description="Test upload for debugging",
                file_type="Document",
                sensitivity="LOW",
                organism="Test",
                sample_count=1,
                is_public=True,
                size_bytes=len(test_content),
                encrypted_path=encrypted_path,
                hash_value=encryption_result.get('hash', ''),
                owner_id=1,
                owner_name="Debug User",
                institution="Debug University"
            )
            
            session.add(test_file)
            session.commit()
            
            print("✅ Database insertion successful!")
            
            # Verify it was saved
            saved_file = session.query(DNAFile).filter_by(filename="test_upload.txt").first()
            if saved_file:
                print(f"✅ File found in database:")
                print(f"   ID: {saved_file.id}")
                print(f"   Filename: {saved_file.filename}")
                print(f"   Size: {saved_file.size_bytes} bytes")
                print(f"   Created: {saved_file.created_at}")
            else:
                print("❌ File not found in database!")
                
        except Exception as e:
            session.rollback()
            print(f"❌ Database error: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            session.close()
    else:
        print(f"❌ Encryption failed: {encryption_result.get('error', 'Unknown')}")
    
    # Cleanup
    if os.path.exists(test_file_path):
        os.remove(test_file_path)
    if os.path.exists(encrypted_path):
        os.remove(encrypted_path)
    
    print("\n📊 Checking existing files in database...")
    session = SessionLocal()
    try:
        file_count = session.query(DNAFile).count()
        print(f"Total files in database: {file_count}")
        
        if file_count > 0:
            files = session.query(DNAFile).limit(5).all()
            for f in files:
                print(f"  - {f.filename} (ID: {f.id}, Owner: {f.owner_name})")
    finally:
        session.close()

if __name__ == "__main__":
    test_upload_mechanism()