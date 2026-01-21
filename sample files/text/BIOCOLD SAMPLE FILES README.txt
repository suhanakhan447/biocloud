BIOCOLD SAMPLE FILES README
===========================

This folder contains sample files for demonstrating the BioCloud system.

FILE TYPES:
1. DNA Files (.fasta, .fastq) - For testing DNA uploads
2. Documents (.txt, .pdf) - For testing document uploads
3. Test Files - Small files for quick testing

HOW TO USE:
1. Login with different user roles
2. Upload appropriate files for each role
3. Test access control between roles

ROLE-SPECIFIC FILES:

ADMIN:
- Can upload ALL file types

CLINICIAN:
- Upload patient_dna.fasta + clinical_summary.txt (together)
- Upload research documents

RESEARCHER:
- Upload research_dna.fasta
- Upload research_paper.txt
- CANNOT upload patient DNA

STUDENT:
- Upload student_assignment.txt
- Upload study materials
- CANNOT upload ANY DNA files

PUBLIC:
- Upload public_article.txt
- CANNOT upload DNA files

NOTE: Rename .txt files to appropriate extensions for testing.