# generate_sample_files.py
import os
import json
from datetime import datetime, timedelta
from database import SessionLocal, User, DNAFile
import secrets
import hashlib

def generate_file_id(filename, user_id):
    """Generate unique file ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    hash_input = f"{filename}_{user_id}_{timestamp}_{secrets.token_hex(4)}"
    return f"FILE_{hashlib.sha256(hash_input.encode()).hexdigest()[:12].upper()}"

def create_sample_files():
    """Create sample files for all demo users"""
    session = SessionLocal()
    
    try:
        print("Creating sample files for all users...")
        
        # Get all users
        users = session.query(User).all()
        user_files_count = {}
        
        for user in users:
            print(f"\n📁 Creating files for: {user.username} ({user.role})")
            files_created = 0
            
            # Create directory for sample files
            os.makedirs("data/encrypted_files", exist_ok=True)
            os.makedirs("data/temp", exist_ok=True)
            
            # Create sample files based on user role
            if user.role == 'Admin':
                # Admin gets all types of files
                
                # 1. Research Paper (Document)
                file1 = DNAFile(
                    id=generate_file_id("research_paper.pdf", user.id),
                    filename="Genomic_Research_Paper.pdf",
                    description="Comprehensive analysis of genetic markers for cancer research",
                    file_type="Research Paper",
                    sensitivity="MEDIUM",
                    organism="Homo sapiens",
                    sample_count=150,
                    is_public=False,
                    size_bytes=1024000,  # 1MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_1.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file1)
                files_created += 1
                print(f"  ✅ Created: Research Paper")
                
                # 2. Patient DNA Data (DNA_SEQUENCE)
                file2 = DNAFile(
                    id=generate_file_id("patient_dna.fasta", user.id),
                    filename="Patient_BRCA1_Variant.fasta",
                    description="DNA sequencing data for breast cancer patient with BRCA1 mutation",
                    file_type="DNA_SEQUENCE",
                    sensitivity="HIGH",
                    organism="Homo sapiens",
                    sample_count=1,
                    is_public=False,
                    size_bytes=5120000,  # 5MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_2.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file2)
                files_created += 1
                print(f"  ✅ Created: Patient DNA (HIGH sensitivity)")
                
                # 3. Public Research Data (DNA_SEQUENCE)
                file3 = DNAFile(
                    id=generate_file_id("public_research.fasta", user.id),
                    filename="1000_Genomes_Subset.fasta",
                    description="Publicly available genome data from 1000 Genomes Project",
                    file_type="DNA_SEQUENCE",
                    sensitivity="LOW",
                    organism="Homo sapiens",
                    sample_count=50,
                    is_public=True,
                    size_bytes=3072000,  # 3MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_3.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file3)
                files_created += 1
                print(f"  ✅ Created: Public DNA (LOW sensitivity)")
                
                # 4. Admin Report (Document)
                file4 = DNAFile(
                    id=generate_file_id("admin_report.docx", user.id),
                    filename="System_Audit_Report.docx",
                    description="Monthly security audit and system usage report",
                    file_type="Report",
                    sensitivity="HIGH",
                    organism="N/A",
                    sample_count=1,
                    is_public=False,
                    size_bytes=512000,  # 0.5MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_4.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file4)
                files_created += 1
                print(f"  ✅ Created: Admin Report")
                
            elif user.role == 'Clinician':
                # Clinician gets patient data and research files
                
                # 1. Patient DNA Sequence (HIGH sensitivity)
                file1 = DNAFile(
                    id=generate_file_id("clinical_dna.fasta", user.id),
                    filename=f"Patient_{secrets.token_hex(4)}_DNA.fasta",
                    description=f"Clinical DNA sequencing for diagnostic purposes - {user.full_name}",
                    file_type="DNA_SEQUENCE",
                    sensitivity="HIGH",
                    organism="Homo sapiens",
                    sample_count=1,
                    is_public=False,
                    size_bytes=4096000,  # 4MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_1.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file1)
                files_created += 1
                print(f"  ✅ Created: Patient DNA (HIGH sensitivity)")
                
                # 2. Patient Summary (Document - MEDIUM sensitivity for researchers)
                file2 = DNAFile(
                    id=generate_file_id("clinical_summary.txt", user.id),
                    filename=f"Clinical_Summary_{secrets.token_hex(4)}.txt",
                    description="Clinical summary and diagnosis report",
                    file_type="DOCUMENT",
                    sensitivity="MEDIUM",
                    organism="Homo sapiens",
                    sample_count=1,
                    is_public=False,
                    size_bytes=256000,  # 0.25MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_2.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file2)
                files_created += 1
                print(f"  ✅ Created: Clinical Summary (MEDIUM sensitivity)")
                
                # 3. Research Paper Access (Public document)
                file3 = DNAFile(
                    id=generate_file_id("medical_journal.pdf", user.id),
                    filename="Cancer_Research_Journal.pdf",
                    description="Medical journal article on latest cancer treatments",
                    file_type="Article",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=1,
                    is_public=True,
                    size_bytes=2048000,  # 2MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_3.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file3)
                files_created += 1
                print(f"  ✅ Created: Medical Journal Article")
                
            elif user.role == 'Researcher':
                # Researcher gets research data and papers
                
                # 1. Research DNA Data (LOW sensitivity)
                file1 = DNAFile(
                    id=generate_file_id("research_data.fasta", user.id),
                    filename="Genome_Wide_Association_Study.fasta",
                    description="GWAS data for diabetes research study",
                    file_type="DNA_SEQUENCE",
                    sensitivity="LOW",
                    organism="Homo sapiens",
                    sample_count=100,
                    is_public=False,
                    size_bytes=6144000,  # 6MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_1.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file1)
                files_created += 1
                print(f"  ✅ Created: Research DNA (LOW sensitivity)")
                
                # 2. Research Paper (Document)
                file2 = DNAFile(
                    id=generate_file_id("research_paper.docx", user.id),
                    filename=f"{user.full_name}_Research_Paper.docx",
                    description="Research paper submitted for publication",
                    file_type="Research Paper",
                    sensitivity="MEDIUM",
                    organism="N/A",
                    sample_count=1,
                    is_public=False,
                    size_bytes=1536000,  # 1.5MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_2.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file2)
                files_created += 1
                print(f"  ✅ Created: Research Paper")
                
                # 3. Dataset (CSV file)
                file3 = DNAFile(
                    id=generate_file_id("research_data.csv", user.id),
                    filename="Experimental_Results.csv",
                    description="Statistical analysis results from research experiments",
                    file_type="Dataset",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=50,
                    is_public=True,
                    size_bytes=512000,  # 0.5MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_3.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file3)
                files_created += 1
                print(f"  ✅ Created: Research Dataset")
                
            elif user.role == 'Student':
                # Student gets study materials and assignments
                
                # 1. Study Notes (Document)
                file1 = DNAFile(
                    id=generate_file_id("study_notes.pdf", user.id),
                    filename="Genetics_Lecture_Notes.pdf",
                    description="Lecture notes from genetics course",
                    file_type="Study Notes",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=1,
                    is_public=True,
                    size_bytes=1024000,  # 1MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_1.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file1)
                files_created += 1
                print(f"  ✅ Created: Study Notes")
                
                # 2. Assignment (Document)
                file2 = DNAFile(
                    id=generate_file_id("assignment.docx", user.id),
                    filename="Bioinformatics_Assignment.docx",
                    description="Bioinformatics programming assignment submission",
                    file_type="Assignment",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=1,
                    is_public=False,
                    size_bytes=256000,  # 0.25MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_2.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file2)
                files_created += 1
                print(f"  ✅ Created: Assignment")
                
                # 3. Lab Report (Document)
                file3 = DNAFile(
                    id=generate_file_id("lab_report.pdf", user.id),
                    filename="DNA_Extraction_Lab_Report.pdf",
                    description="Laboratory report for DNA extraction experiment",
                    file_type="Lab Report",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=1,
                    is_public=False,
                    size_bytes=768000,  # 0.75MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_3.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file3)
                files_created += 1
                print(f"  ✅ Created: Lab Report")
                
            elif user.role == 'Public':
                # Public user gets basic documents
                
                # 1. Public Article (Document)
                file1 = DNAFile(
                    id=generate_file_id("article.pdf", user.id),
                    filename="Introduction_to_Genetics.pdf",
                    description="Introductory article about genetics for general public",
                    file_type="Article",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=1,
                    is_public=True,
                    size_bytes=512000,  # 0.5MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_1.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file1)
                files_created += 1
                print(f"  ✅ Created: Public Article")
                
                # 2. Personal Document (Document)
                file2 = DNAFile(
                    id=generate_file_id("personal_notes.txt", user.id),
                    filename="My_Health_Notes.txt",
                    description="Personal health and wellness notes",
                    file_type="Personal Notes",
                    sensitivity="LOW",
                    organism="N/A",
                    sample_count=1,
                    is_public=False,
                    size_bytes=128000,  # 0.125MB
                    encrypted_path=f"data/encrypted_files/sample_{user.id}_2.enc",
                    hash_value=secrets.token_hex(32),
                    owner_id=user.id,
                    owner_name=user.full_name,
                    institution=user.institution
                )
                session.add(file2)
                files_created += 1
                print(f"  ✅ Created: Personal Notes")
                
            user_files_count[user.username] = files_created
        
        session.commit()
        print(f"\n🎉 Sample files created successfully!")
        print("\n📊 Summary:")
        for username, count in user_files_count.items():
            print(f"  {username}: {count} files")
        
        print("\n📍 File Visibility Test Cases Created:")
        print("• Admins can see ALL files")
        print("• Clinicians can see LOW DNA + their own HIGH DNA")
        print("• Researchers can see LOW/MEDIUM files")
        print("• Students can see documents only (NO DNA)")
        print("• Public users can see public documents only (NO DNA)")
        
    except Exception as e:
        session.rollback()
        print(f"❌ Error creating sample files: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    create_sample_files()