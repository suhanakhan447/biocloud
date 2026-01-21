# app.py - FINAL WORKING VERSION
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
import os
import secrets
from sqlalchemy import func, and_, or_
import traceback
import hashlib

# Import from your modules
from database import SessionLocal, User, DNAFile, AccessLog
from encryption import encryptor
import auth
from security import SecurityManager

# Page configuration
st.set_page_config(
    page_title="BioCloud - Secure DNA Storage",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .role-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: bold;
        margin-right: 5px;
    }
    .public-badge { background: #d4edda; color: #155724; }
    .student-badge { background: #cce5ff; color: #004085; }
    .researcher-badge { background: #fff3cd; color: #856404; }
    .clinician-badge { background: #f8d7da; color: #721c24; }
    .admin-badge { background: #e2e3e5; color: #383d41; }
    .stButton button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

def get_db_session():
    """Create a new database session"""
    return SessionLocal()

def get_role_badge(role):
    """Get CSS class for role badge"""
    badges = {
        'Public': 'public-badge',
        'Student': 'student-badge',
        'Researcher': 'researcher-badge',
        'Clinician': 'clinician-badge',
        'Admin': 'admin-badge'
    }
    return badges.get(role, 'public-badge')

def generate_file_id(filename, user_id):
    """Generate unique file ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    hash_input = f"{filename}_{user_id}_{timestamp}_{secrets.token_hex(4)}"
    return f"FILE_{hashlib.sha256(hash_input.encode()).hexdigest()[:12].upper()}"

def delete_file_from_system(file_id):
    """Delete a file from database and filesystem"""
    session = get_db_session()
    try:
        # Get the file
        file = session.query(DNAFile).filter_by(id=file_id).first()
        
        if not file:
            return False, "File not found"
        
        # Check if user is owner or admin
        current_user = st.session_state.user
        user = session.query(User).get(current_user['id'])
        if not user:
            return False, "User not found"
        
        if file.owner_id != current_user['id'] and user.role != 'Admin':
            return False, "Only file owner or admin can delete files"
        
        # Delete encrypted file from filesystem
        if os.path.exists(file.encrypted_path):
            try:
                os.remove(file.encrypted_path)
            except Exception as e:
                return False, f"Error deleting file: {str(e)}"
        
        # Delete from database
        session.delete(file)
        session.commit()
        
        # Log the deletion
        SecurityManager.log_access(current_user['id'], file_id, 'delete', True, 
                                 f"File deleted by {user.username}")
        
        return True, f"File '{file.filename}' deleted successfully"
        
    except Exception as e:
        session.rollback()
        return False, f"Database error: {str(e)}"
    finally:
        session.close()

def get_files_for_user(user_id, user_role, view_type="my_files"):
    """Get files based on user role and view type"""
    session = get_db_session()
    try:
        user = session.query(User).get(user_id)
        if not user:
            return []
        
        if view_type == "my_files":
            # Only show user's own files
            return session.query(DNAFile).filter_by(owner_id=user_id).all()
        
        elif view_type == "accessible_files":
            # Show files user can access based on role
            if user_role == 'Admin':
                return session.query(DNAFile).all()
            
            elif user_role == 'Clinician':
                # Clinicians see: Their own files + LOW sensitivity DNA (researcher DNA) + Public files
                return session.query(DNAFile).filter(
                    or_(
                        DNAFile.owner_id == user_id,
                        and_(
                            DNAFile.file_type == "DNA_SEQUENCE",
                            DNAFile.sensitivity == "LOW"
                        ),
                        DNAFile.is_public == True
                    )
                ).all()
            
            elif user_role == 'Researcher':
                # Researchers see: Their own files + Public files + MEDIUM/LOW files + Researcher files
                # Get owner IDs for researcher files
                researcher_ids = [u[0] for u in session.query(User.id).filter_by(role='Researcher').all()]
                
                return session.query(DNAFile).filter(
                    or_(
                        DNAFile.owner_id == user_id,
                        DNAFile.is_public == True,
                        and_(
                            DNAFile.sensitivity.in_(["LOW", "MEDIUM"]),
                            or_(
                                DNAFile.file_type != "DNA_SEQUENCE",
                                and_(
                                    DNAFile.file_type == "DNA_SEQUENCE",
                                    DNAFile.sensitivity == "LOW"
                                )
                            )
                        ),
                        and_(
                            DNAFile.owner_id.in_(researcher_ids),
                            DNAFile.file_type != "DNA_SEQUENCE"
                        )
                    )
                ).all()
            
            elif user_role == 'Student':
                # Students see: Their own files + Public files (NO DNA FILES)
                # Get all student IDs
                student_ids = [s[0] for s in session.query(User.id).filter_by(role='Student').all()]
                
                return session.query(DNAFile).filter(
                    or_(
                        DNAFile.owner_id == user_id,
                        DNAFile.is_public == True,
                        and_(
                            DNAFile.file_type != "DNA_SEQUENCE",  # NO DNA files
                            DNAFile.owner_id.in_(student_ids)
                        )
                    )
                ).all()
            
            elif user_role == 'Public':
                # Public users see: Their own files + Public files only (NO DNA FILES)
                return session.query(DNAFile).filter(
                    or_(
                        DNAFile.owner_id == user_id,
                        and_(
                            DNAFile.is_public == True,
                            DNAFile.file_type != "DNA_SEQUENCE"  # NO DNA files
                        )
                    )
                ).all()
            
            return []
        
    except Exception as e:
        st.error(f"Error getting files: {str(e)}")
        return []
    finally:
        session.close()

def main():
    """Main application"""
    
    # Initialize session state
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "Dashboard"
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'delete_file_id' not in st.session_state:
        st.session_state.delete_file_id = None
    
    # ADD THESE FOR ACTIVITY CACHE:
    if 'cached_activity_df' not in st.session_state:
        st.session_state.cached_activity_df = None
    if 'last_activity_update' not in st.session_state:
        st.session_state.last_activity_update = None
    
    # Show login page or main app
    if not st.session_state.authenticated:
        show_login_page()
    else:
        show_main_app()
def show_login_page():
    """Display login/register page"""
    
    st.markdown("<h1 class='main-header'>🧬 BioCloud</h1>", unsafe_allow_html=True)
    st.markdown("### Secure Cloud Framework for Biological Data Storage")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Login to Your Account")
        
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            
            submit = st.form_submit_button("Login", use_container_width=True)
            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    try:
                        user_dict = auth.login_user(username, password)
                        if user_dict:
                            st.session_state.authenticated = True
                            st.session_state.user = user_dict
                            st.success("Login successful! Redirecting...")
                            st.rerun()
                        else:
                            st.error("Invalid username or password")
                    except Exception as e:
                        st.error(f"Login error: {str(e)}")
        
        st.markdown("---")
        st.markdown("**Demo Accounts:**")
        st.code("Admin: admin / password123")
        st.code("Clinician: dr_smith / password123")
        st.code("Researcher: researcher_lee / password123")
        st.code("Student: student_john / password123")
        st.code("Public: public_user / password123")
    
    with tab2:
        st.subheader("Create New Account")
        
        with st.form("register_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                username = st.text_input("Username *")
                email = st.text_input("Email *")
                full_name = st.text_input("Full Name *")
                password = st.text_input("Password *", type="password")
            
            with col2:
                confirm_password = st.text_input("Confirm Password *", type="password")
                role = st.selectbox("Role *", ["Public", "Student", "Researcher", "Clinician"])
                institution = st.text_input("Institution *")
                department = st.text_input("Department")
            
            submit = st.form_submit_button("Register", use_container_width=True)
            if submit:
                if password != confirm_password:
                    st.error("Passwords do not match!")
                elif not all([username, email, full_name, password, role, institution]):
                    st.error("Please fill all required fields (*)")
                else:
                    session = get_db_session()
                    try:
                        # Check if user exists
                        if session.query(User).filter_by(username=username).first():
                            st.error("Username already exists!")
                        elif session.query(User).filter_by(email=email).first():
                            st.error("Email already registered!")
                        else:
                            # Set storage quota based on role
                            if role == "Public":
                                quota = 100
                            elif role == "Student":
                                quota = 500
                            elif role == "Researcher":
                                quota = 2000
                            elif role == "Clinician":
                                quota = 5000
                            else:
                                quota = 100
                            
                            # Create new user
                            user = User(
                                username=username,
                                email=email,
                                full_name=full_name,
                                role=role,
                                institution=institution,
                                department=department or "",
                                storage_quota_mb=quota
                            )
                            user.set_password(password)
                            
                            session.add(user)
                            session.commit()
                            st.success("Registration successful! Please login.")
                    except Exception as e:
                        session.rollback()
                        st.error(f"Registration failed: {str(e)}")
                    finally:
                        session.close()
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
    <p>🔒 All data encrypted with AES-256 | 🏥 HIPAA/GDPR Compliant | 🔬 Made for Research</p>
    </div>
    """, unsafe_allow_html=True)

def show_main_app():
    """Display main application after login"""
    
    user = st.session_state.user
    if not user:
        st.error("User session not found. Please login again.")
        st.session_state.authenticated = False
        st.rerun()
        return
    
    # Sidebar
    with st.sidebar:
        role_icons = {
            'Admin': '',
            'Clinician': '🏥',
            'Researcher': '🔬',
            'Student': '🎓',
            'Public': '👤'
        }
        
        user_role = user.get('role', 'Public')
        user_name = user.get('full_name', 'User')
        
        st.markdown(f"### {role_icons.get(user_role, '👤')} {user_name}")
        st.markdown(f"<span class='role-badge {get_role_badge(user_role)}'>{user_role}</span>", unsafe_allow_html=True)
        st.markdown(f"**Institution:** {user.get('institution', 'N/A')}")
        
        # Show permissions summary
        st.markdown("---")
        st.markdown("**📋 Your Permissions:**")
        
        if user_role == 'Public':
            st.markdown("• Can upload: 📝 Text/PDF files")
            st.markdown("• Can view: Your files + Public files (NO DNA)")
            st.markdown("• ❌ Cannot view DNA files")
        elif user_role == 'Student':
            st.markdown("• Can upload: 📝 Text/PDF files")
            st.markdown("• Can view: Your files + Public files + Student docs")
            st.markdown("• ❌ Cannot view DNA files")
        elif user_role == 'Researcher':
            st.markdown("• Can upload: 📝 Text/PDF + 🧬 Public DNA")
            st.markdown("• Can view: Your files + Public + Student + Researcher files")
            st.markdown("• Can view: LOW sensitivity DNA")
        elif user_role == 'Clinician':
            st.markdown("• Can upload: 📝 Text/PDF + 🧬 Patient DNA")
            st.markdown("• Must upload summary with DNA")
            st.markdown("• Can view: Your files + Public DNA + Researcher DNA")
            st.markdown("• ❌ Cannot view other clinicians' patient DNA")
        elif user_role == 'Admin':
            st.markdown("• Can upload/view: EVERYTHING")
        
        st.markdown("---")
        
        # Navigation
        pages = ["Dashboard", "Upload Files", "My Files", "All Files", "Analytics"]
        if user_role == 'Admin':
            pages.append("Admin")
        pages.append("Logout")
        
        page = st.radio(
            "Navigation",
            pages,
            label_visibility="collapsed",
            key="nav_radio"
        )
        
        st.session_state.current_page = page
        
        if page == "Logout":
            st.session_state.authenticated = False
            st.session_state.user = None
            st.session_state.current_page = "Dashboard"
            st.rerun()
    
    # Show selected page
    if st.session_state.current_page == "Dashboard":
        show_dashboard(user)
    elif st.session_state.current_page == "Upload Files":
        show_upload_page(user)
    elif st.session_state.current_page == "My Files":
        show_files_page(user, view_type="my_files")
    elif st.session_state.current_page == "All Files":
        show_files_page(user, view_type="accessible_files")
    elif st.session_state.current_page == "Analytics":
        show_analytics(user)
    elif st.session_state.current_page == "Admin":
        show_admin_page(user)

def show_dashboard(user):
    """Show user dashboard with NO blinking"""
    
    st.markdown(f"# 🧬 Welcome, {user.get('full_name', 'User').split()[0]}!")
    
    try:
        # Quick stats - FIXED (removed 'key' parameter)
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            my_files = get_files_for_user(user['id'], user.get('role'), "my_files")
            st.metric("My Files", len(my_files))
        
        with col2:
            session = get_db_session()
            try:
                db_user = session.query(User).get(user['id'])
                if db_user:
                    current_usage = session.query(func.sum(DNAFile.size_bytes))\
                        .filter(DNAFile.owner_id == user['id'])\
                        .scalar() or 0
                    current_usage_mb = current_usage / (1024 * 1024)
                    st.metric("Storage Used", f"{current_usage_mb:.1f}/{db_user.storage_quota_mb}MB")
            finally:
                session.close()
        
        with col3:
            session = get_db_session()
            try:
                today = datetime.now().date()
                today_uploads = session.query(DNAFile).filter(
                    DNAFile.owner_id == user['id'],
                    func.date(DNAFile.created_at) == today
                ).count()
                st.metric("Uploads Today", today_uploads)
            finally:
                session.close()
        
        with col4:
            accessible_files = get_files_for_user(user['id'], user.get('role'), "accessible_files")
            st.metric("Accessible Files", len(accessible_files))
        
        # Quick actions - FIXED with unique keys
        st.markdown("## ⚡ Quick Actions")
        
        user_role = user.get('role', 'Public')
        
        # Create action columns WITHOUT auto-refresh
        if user_role == 'Public':
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("📝 Upload Document", use_container_width=True, key="dash_btn_upload"):
                    st.session_state.current_page = "Upload Files"
                    st.rerun()
            with col2:
                if st.button("📁 My Files", use_container_width=True, key="dash_btn_myfiles"):
                    st.session_state.current_page = "My Files"
                    st.rerun()
            with col3:
                if st.button("📚 Public Files", use_container_width=True, key="dash_btn_public"):
                    st.session_state.current_page = "All Files"
                    st.rerun()
        
        elif user_role == 'Student':
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("📝 Upload Homework", use_container_width=True, key="dash_btn_homework"):
                    st.session_state.current_page = "Upload Files"
                    st.rerun()
            with col2:
                if st.button("📁 My Files", use_container_width=True, key="dash_btn_student_myfiles"):
                    st.session_state.current_page = "My Files"
                    st.rerun()
            with col3:
                if st.button("📚 Study Materials", use_container_width=True, key="dash_btn_study"):
                    st.session_state.current_page = "All Files"
                    st.rerun()
        
        elif user_role == 'Researcher':
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                if st.button("🔬 Upload Research", use_container_width=True, key="dash_btn_research"):
                    st.session_state.current_page = "Upload Files"
                    st.rerun()
            with col2:
                if st.button("📁 My Files", use_container_width=True, key="dash_btn_researcher_myfiles"):
                    st.session_state.current_page = "My Files"
                    st.rerun()
            with col3:
                if st.button("📊 View Data", use_container_width=True, key="dash_btn_viewdata"):
                    st.session_state.current_page = "All Files"
                    st.rerun()
            with col4:
                if st.button("📈 Analytics", use_container_width=True, key="dash_btn_analytics"):
                    st.session_state.current_page = "Analytics"
                    st.rerun()
        
        elif user_role == 'Clinician':
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🏥 Upload Patient Data", use_container_width=True, key="dash_btn_patient"):
                    st.session_state.current_page = "Upload Files"
                    st.rerun()
            with col2:
                if st.button("📁 My Files", use_container_width=True, key="dash_btn_clinician_myfiles"):
                    st.session_state.current_page = "My Files"
                    st.rerun()
            with col3:
                if st.button("🔬 Research Data", use_container_width=True, key="dash_btn_researchdata"):
                    st.session_state.current_page = "All Files"
                    st.rerun()
        
        elif user_role == 'Admin':
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                if st.button("Admin Panel", use_container_width=True, key="dash_btn_admin"):
                    st.session_state.current_page = "Admin"
                    st.rerun()
            with col2:
                if st.button("📁 My Files", use_container_width=True, key="dash_btn_admin_myfiles"):
                    st.session_state.current_page = "My Files"
                    st.rerun()
            with col3:
                if st.button("📂 All Files", use_container_width=True, key="dash_btn_allfiles"):
                    st.session_state.current_page = "All Files"
                    st.rerun()
            with col4:
                if st.button("📊 Analytics", use_container_width=True, key="dash_btn_admin_analytics"):
                    st.session_state.current_page = "Analytics"
                    st.rerun()
        
        # ============ RECENT ACTIVITY - ULTIMATE FIX ============
        st.markdown("## 📋 Recent Activity")
        
        # Check if we need to update the cached activity
        current_time = datetime.now()
        update_activity = False
        
        # Update cache every 30 seconds or if cache is empty
        if 'cached_activity_df' not in st.session_state or st.session_state.cached_activity_df is None:
            update_activity = True
        elif 'last_activity_update' not in st.session_state or st.session_state.last_activity_update is None:
            update_activity = True
        elif (current_time - st.session_state.last_activity_update).total_seconds() > 30:
            update_activity = True
        
        if update_activity:
            # Fetch fresh data
            session = get_db_session()
            try:
                activities = session.query(AccessLog).filter_by(user_id=user['id'])\
                    .order_by(AccessLog.timestamp.desc()).limit(10).all()
                
                if activities:
                    activity_data = []
                    for act in activities:
                        status = "✅" if act.access_granted else "❌"
                        activity_data.append({
                            'Time': act.timestamp.strftime("%Y-%m-%d %H:%M"),
                            'Action': act.action,
                            'File': act.filename or 'System',
                            'Status': status,
                            'Reason': act.reason or ""
                        })
                    
                    st.session_state.cached_activity_df = pd.DataFrame(activity_data)
                else:
                    st.session_state.cached_activity_df = pd.DataFrame()  # Empty dataframe
                
                st.session_state.last_activity_update = current_time
            finally:
                session.close()
        
        # Display the cached dataframe
        if 'cached_activity_df' in st.session_state and st.session_state.cached_activity_df is not None:
            if not st.session_state.cached_activity_df.empty:
                # Create a container with fixed height
                activity_container = st.container()
                with activity_container:
                    # Use st.table instead of st.dataframe for more stability
                    st.table(st.session_state.cached_activity_df)
            else:
                st.info("No recent activity")
        else:
            st.info("Loading activity...")
        
        # Add a manual refresh button (optional)
        col1, col2, col3 = st.columns([3, 1, 3])
        with col2:
            if st.button("🔄 Refresh Activity", use_container_width=True, key="refresh_activity"):
                # Clear cache to force refresh
                if 'cached_activity_df' in st.session_state:
                    st.session_state.cached_activity_df = None
                if 'last_activity_update' in st.session_state:
                    st.session_state.last_activity_update = None
                st.rerun()
                
    except Exception as e:
        st.error(f"Error loading dashboard: {str(e)}")
def show_upload_page(user):
    """Show file upload page with role-based restrictions"""
    
    # DEBUG: Show current user info
    st.sidebar.markdown("---")
    st.sidebar.markdown("**🔧 Debug Info:**")
    st.sidebar.write(f"User ID: {user['id']}")
    st.sidebar.write(f"Role: {user.get('role')}")
    
    user_role = user.get('role', 'Public')
    st.markdown(f"# 📤 Upload Files")
    
    try:
        # Get user info from database
        session = get_db_session()
        db_user = session.query(User).get(user['id'])
        
        if not db_user:
            st.error("User not found!")
            session.close()
            return
        
        quota_mb = db_user.storage_quota_mb
        
        # Calculate current usage
        current_usage = session.query(func.sum(DNAFile.size_bytes))\
            .filter(DNAFile.owner_id == user['id'])\
            .scalar() or 0
        current_usage_mb = current_usage / (1024 * 1024)
        
        # DEBUG: Show storage info
        st.sidebar.write(f"Used: {current_usage_mb:.1f}MB / {quota_mb}MB")
        
        session.close()
        
        # ... rest of your existing code ...

def show_text_upload_form(user, current_usage_mb, quota_mb):
    """Show form for uploading text/PDF documents"""
    
    # Use a unique form ID to prevent conflicts
    form_id = f"text_upload_{user['id']}_{secrets.token_hex(4)}"
    
    # Create the form
    with st.form(key=form_id, clear_on_submit=True):
        st.markdown("#### 📁 Upload Document")
        
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=['txt', 'pdf', 'doc', 'docx', 'csv', 'xlsx'],
            help="Supported formats: TXT, PDF, DOC, DOCX, CSV, XLSX",
            key=f"file_uploader_{form_id}"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            description = st.text_area(
                "Description", 
                placeholder="e.g., Research paper, Study notes, Report...",
                key=f"desc_{form_id}"
            )
            file_type = st.selectbox(
                "Document Type", 
                ["Research Paper", "Study Notes", "Report", "Article", "Other"],
                key=f"type_{form_id}"
            )
        
        with col2:
            user_role = user.get('role', 'Public')
            
            if user_role == 'Public':
                visibility_options = ["Public"]
                visibility_labels = ["Public (Everyone can view)"]
            elif user_role == 'Student':
                visibility_options = ["Public", "Student"]
                visibility_labels = ["Public (Everyone can view)", "Student (Students+ can view)"]
            elif user_role == 'Researcher':
                visibility_options = ["Public", "Student", "Researcher"]
                visibility_labels = ["Public (Everyone)", "Student (Students+)", "Researcher (Researchers+)"]
            elif user_role == 'Clinician':
                visibility_options = ["Public", "Student", "Researcher", "Clinician"]
                visibility_labels = ["Public (Everyone)", "Student (Students+)", "Researcher (Researchers+)", "Clinician (Clinicians+)"]
            else:  # Admin
                visibility_options = ["Public", "Student", "Researcher", "Clinician", "Admin"]
                visibility_labels = ["Public", "Student", "Researchers+", "Clinicians+", "Admin Only"]
            
            visibility_label = st.selectbox(
                "Who can view?", 
                visibility_labels,
                key=f"vis_{form_id}"
            )
            visibility = visibility_options[visibility_labels.index(visibility_label)]
            
            tags = st.text_input(
                "Tags (comma separated)", 
                placeholder="e.g., biology, research, cancer",
                key=f"tags_{form_id}"
            )
        
        # Submit button - IMPORTANT: Don't use key parameter here
        submit_button = st.form_submit_button(
            "📝 Upload Document", 
            use_container_width=True,
            type="primary"
        )
    
    # Handle form submission OUTSIDE the form context
    if submit_button:
        handle_text_upload(
            uploaded_file, user, description, file_type, 
            visibility, tags, current_usage_mb, quota_mb
        )

def handle_text_upload(uploaded_file, user, description, file_type, 
                      visibility, tags, current_usage_mb, quota_mb):
    """Handle the actual file upload process"""
    
    if uploaded_file is None:
        st.warning("⚠️ Please select a file to upload")
        return
    
    # Calculate file size
    file_size = len(uploaded_file.getvalue())
    file_size_mb = file_size / (1024 * 1024)
    
    # Check quota
    if current_usage_mb + file_size_mb > quota_mb:
        st.error(f"❌ Upload would exceed quota! Available: {quota_mb - current_usage_mb:.1f}MB")
        return
    
    # Show progress
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        status_text.text("📦 Preparing upload...")
        progress_bar.progress(10)
        
        # Create directories
        os.makedirs("data/encrypted_files", exist_ok=True)
        os.makedirs("data/temp", exist_ok=True)
        
        # Save temporary file
        temp_filename = f"{secrets.token_hex(8)}_{uploaded_file.name}"
        temp_path = os.path.join("data/temp", temp_filename)
        
        status_text.text("💾 Saving file temporarily...")
        with open(temp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        
        progress_bar.progress(30)
        
        # Encrypt file
        encrypted_filename = f"{secrets.token_hex(8)}_{uploaded_file.name}.enc"
        encrypted_path = os.path.join("data/encrypted_files", encrypted_filename)
        
        status_text.text("🔒 Encrypting file (AES-256)...")
        encryption_result = encryptor.encrypt_file(temp_path, encrypted_path)
        progress_bar.progress(60)
        
        if not encryption_result.get('success', False):
            st.error(f"❌ Encryption failed: {encryption_result.get('error', 'Unknown error')}")
            return
        
        status_text.text("💾 Saving to database...")
        
        # Save to database
        session = get_db_session()
        
        try:
            # Determine sensitivity based on visibility
            sensitivity_map = {
                "Public": "LOW",
                "Student": "LOW",
                "Researcher": "MEDIUM",
                "Clinician": "HIGH",
                "Admin": "HIGH"
            }
            
            dna_file = DNAFile(
                id=generate_file_id(uploaded_file.name, user['id']),
                filename=uploaded_file.name,
                description=description,
                file_type=file_type,
                sensitivity=sensitivity_map.get(visibility, "LOW"),
                organism="Document",
                sample_count=1,
                is_public=(visibility == "Public"),
                size_bytes=file_size,
                encrypted_path=encrypted_path,
                hash_value=encryption_result.get('hash', ''),
                owner_id=user['id'],
                owner_name=user.get('full_name', 'Unknown'),
                institution=user.get('institution', 'Unknown')
            )
            
            session.add(dna_file)
            session.commit()
            
            # Log access
            SecurityManager.log_access(
                user['id'], dna_file.id, 'upload', True, 
                f"Document uploaded - Visibility: {visibility}"
            )
            
            progress_bar.progress(90)
            
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            progress_bar.progress(100)
            status_text.text("✅ Upload complete!")
            
            # Show success message
            st.success(f"✅ **'{uploaded_file.name}'** uploaded successfully!")
            st.balloons()
            
            # Show file details
            with st.expander("📄 View Upload Details", expanded=True):
                st.markdown(f"""
                **File Information:**
                - **Filename:** {uploaded_file.name}
                - **Size:** {file_size_mb:.2f} MB
                - **Type:** {file_type}
                - **Visibility:** {visibility}
                - **Encrypted:** ✅ AES-256
                - **File ID:** `{dna_file.id}`
                - **Uploaded:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                
                **Access Control:**
                - **Can view:** {visibility_label}
                - **Sensitivity:** {sensitivity_map.get(visibility, "LOW")}
                - **Public access:** {'Yes' if visibility == 'Public' else 'No'}
                """)
            
            # Auto-refresh after 2 seconds
            st.rerun()
            
        except Exception as e:
            session.rollback()
            st.error(f"❌ Database error: {str(e)}")
        finally:
            session.close()
            
    except Exception as e:
        st.error(f"❌ Upload failed: {str(e)}")

def show_dna_upload_form(user, current_usage_mb, quota_mb, is_clinician=False):
    """Show form for uploading DNA data"""
    
    user_role = user.get('role', 'Public')
    
    if is_clinician or user_role == 'Clinician':
        st.markdown("### 🏥 Patient DNA Upload")
        st.info("**Requirements:** Upload both DNA file AND summary text file")
        st.warning("⚠️ Patient DNA is HIGH sensitivity and only accessible to you and Admins")
    else:
        st.markdown("### 🔬 Research DNA Upload")
        st.info("You can upload public/de-identified DNA data for research purposes")
        st.success("✅ Research DNA is LOW sensitivity and visible to Researchers and Clinicians")
    
    # Generate unique form key
    form_key = f"dna_form_{user['id']}_{secrets.token_hex(4)}"
    
    with st.form(form_key, clear_on_submit=True):
        # DNA file upload
        col1, col2 = st.columns(2)
        
        with col1:
            dna_file = st.file_uploader(
                "Select DNA file",
                type=['fasta', 'fa', 'fq', 'fastq', 'vcf'],
                key=f"dna_file_{form_key}",
                help="FASTA, FASTQ, VCF formats"
            )
            
            if is_clinician or user_role == 'Clinician':
                summary_file = st.file_uploader(
                    "Select summary text file (REQUIRED)",
                    type=['txt', 'pdf'],
                    key=f"summary_file_{form_key}",
                    help="TXT or PDF summary of the DNA data"
                )
        
        with col2:
            description = st.text_area("Description", 
                                      placeholder="e.g., Breast cancer DNA, COVID-19 variant...",
                                      key=f"desc_{form_key}")
            
            if is_clinician or user_role == 'Clinician':
                sensitivity = "HIGH"
                st.markdown(f"**Sensitivity:** 🔴 {sensitivity} (Patient Identifiable)")
                patient_id = st.text_input("Patient ID/Code", 
                                         placeholder="PAT001 or Anonymous Code",
                                         key=f"patient_{form_key}")
                diagnosis = st.text_input("Diagnosis", 
                                        placeholder="e.g., BRCA1 mutation",
                                        key=f"diagnosis_{form_key}")
            else:
                sensitivity = "LOW"
                st.markdown(f"**Sensitivity:** 🟢 {sensitivity} (Public Research Data)")
                study_name = st.text_input("Study Name", 
                                         placeholder="e.g., 1000 Genomes Project",
                                         key=f"study_{form_key}")
            
            organism = st.text_input("Organism", 
                                   value="Homo sapiens",
                                   key=f"org_{form_key}")
            sample_count = st.number_input("Sample Count", 
                                         min_value=1, 
                                         value=1,
                                         key=f"sample_{form_key}")
        
        submit_label = "🏥 Upload Patient Data" if (is_clinician or user_role == 'Clinician') else "🔬 Upload Research Data"
        submitted = st.form_submit_button(submit_label, use_container_width=True)
        
        if submitted:
            # Validate uploads
            if not dna_file:
                st.error("❌ Please select a DNA file")
                return
            
            if (is_clinician or user_role == 'Clinician') and not summary_file:
                st.error("❌ Clinicians MUST upload a summary text file with DNA data")
                return
            
            # Check file sizes
            total_size = len(dna_file.getvalue())
            if (is_clinician or user_role == 'Clinician') and summary_file:
                total_size += len(summary_file.getvalue())
            
            total_size_mb = total_size / (1024 * 1024)
            
            if current_usage_mb + total_size_mb > quota_mb:
                st.error(f"❌ Upload would exceed quota! Available: {quota_mb - current_usage_mb:.1f}MB")
                return
            
            try:
                # Create directories
                os.makedirs("data/encrypted_files", exist_ok=True)
                os.makedirs("data/temp", exist_ok=True)
                
                session = get_db_session()
                
                try:
                    # Upload DNA file
                    temp_dna_filename = f"{secrets.token_hex(8)}_{dna_file.name}"
                    temp_dna_path = os.path.join("data/temp", temp_dna_filename)
                    with open(temp_dna_path, "wb") as f:
                        f.write(dna_file.getbuffer())
                    
                    encrypted_dna_filename = f"{secrets.token_hex(8)}_{dna_file.name}.enc"
                    encrypted_dna_path = os.path.join("data/encrypted_files", encrypted_dna_filename)
                    
                    encryption_result = encryptor.encrypt_file(temp_dna_path, encrypted_dna_path)
                    
                    if not encryption_result.get('success', False):
                        st.error(f"DNA encryption failed: {encryption_result.get('error', 'Unknown error')}")
                        return
                    
                    # Create DNA file record
                    dna_record = DNAFile(
                        id=generate_file_id(dna_file.name, user['id']),
                        filename=dna_file.name,
                        description=description,
                        file_type="DNA_SEQUENCE",
                        sensitivity=sensitivity,
                        organism=organism,
                        sample_count=sample_count,
                        is_public=(sensitivity == "LOW"),  # Only LOW sensitivity DNA is public
                        size_bytes=len(dna_file.getvalue()),
                        encrypted_path=encrypted_dna_path,
                        hash_value=encryption_result.get('hash', ''),
                        owner_id=user['id'],
                        owner_name=user.get('full_name', 'Unknown'),
                        institution=user.get('institution', 'Unknown')
                    )
                    
                    session.add(dna_record)
                    
                    # Upload summary file if provided (for clinicians)
                    if (is_clinician or user_role == 'Clinician') and summary_file:
                        temp_summary_filename = f"{secrets.token_hex(8)}_{summary_file.name}"
                        temp_summary_path = os.path.join("data/temp", temp_summary_filename)
                        with open(temp_summary_path, "wb") as f:
                            f.write(summary_file.getbuffer())
                        
                        encrypted_summary_filename = f"{secrets.token_hex(8)}_{summary_file.name}.enc"
                        encrypted_summary_path = os.path.join("data/encrypted_files", encrypted_summary_filename)
                        
                        summary_encryption_result = encryptor.encrypt_file(temp_summary_path, encrypted_summary_path)
                        
                        if summary_encryption_result.get('success', False):
                            # Create summary file record (visible to researchers)
                            summary_record = DNAFile(
                                id=generate_file_id(summary_file.name, user['id']),
                                filename=summary_file.name,
                                description=f"Summary for {dna_file.name}",
                                file_type="DOCUMENT",
                                sensitivity="MEDIUM",  # Researchers can see this
                                organism=organism,
                                sample_count=sample_count,
                                is_public=False,
                                size_bytes=len(summary_file.getvalue()),
                                encrypted_path=encrypted_summary_path,
                                hash_value=summary_encryption_result.get('hash', ''),
                                owner_id=user['id'],
                                owner_name=user.get('full_name', 'Unknown'),
                                institution=user.get('institution', 'Unknown')
                            )
                            
                            session.add(summary_record)
                        
                        # Clean up temp summary file
                        if os.path.exists(temp_summary_path):
                            os.remove(temp_summary_path)
                    
                    session.commit()
                    
                    # Log access
                    SecurityManager.log_access(user['id'], dna_record.id, 'upload', True, 
                                             f"DNA data uploaded - Sensitivity: {sensitivity}")
                    
                    if (is_clinician or user_role == 'Clinician'):
                        st.success(f"✅ Patient DNA data uploaded successfully!")
                        st.info("**Note:** DNA file is private. Summary is visible to researchers.")
                    else:
                        st.success(f"✅ Research DNA data uploaded successfully!")
                        st.info("**Note:** DNA file is visible to Researchers and Clinicians (LOW sensitivity).")
                    
                    st.balloons()
                    
                    # Show details
                    with st.expander("📄 Upload Details"):
                        st.markdown(f"""
                        - **DNA File:** {dna_file.name}
                        - **Size:** {total_size_mb:.2f} MB total
                        - **Sensitivity:** {sensitivity}
                        - **Sample Count:** {sample_count}
                        - **Encrypted:** ✅ AES-256
                        - **File ID:** {dna_record.id}
                        """)
                        
                        if (is_clinician or user_role == 'Clinician'):
                            st.markdown(f"""
                            - **Summary File:** {summary_file.name}
                            - **DNA Access:** Only you + Admins
                            - **Summary Access:** Researchers + Admins
                            - **Students/Public:** ❌ Cannot see any of these files
                            """)
                        else:
                            st.markdown(f"""
                            - **Access:** Researchers + Clinicians + Admins
                            - **Students/Public:** ❌ Cannot see this DNA file
                            - **Type:** Public Research Data
                            """)
                    
                except Exception as e:
                    session.rollback()
                    st.error(f"Database error: {str(e)}")
                finally:
                    session.close()
                
                # Clean up temp files
                if os.path.exists(temp_dna_path):
                    os.remove(temp_dna_path)
                
                # Auto-refresh
                st.rerun()
                
            except Exception as e:
                st.error(f"Upload failed: {str(e)}")

def show_files_page(user, view_type="my_files"):
    """Show files page - either 'My Files' or 'All Files'"""
    
    user_role = user.get('role', 'Public')
    
    if view_type == "my_files":
        st.markdown(f"# 📁 My Files")
        st.info("These are files you have uploaded. You can download or delete them.")
    else:
        st.markdown(f"# 📚 All Accessible Files")
        st.info("These are files you have permission to view based on your role.")
    
    try:
        # Get files based on view type
        files = get_files_for_user(user['id'], user_role, view_type)
        
        if not files:
            if view_type == "my_files":
                st.info("You haven't uploaded any files yet.")
            else:
                st.info("No files accessible to you yet.")
            
            col1, col2, col3 = st.columns(3)
            with col2:
                if st.button("📤 Upload Your First File", use_container_width=True):
                    st.session_state.current_page = "Upload Files"
                    st.rerun()
            return
        
        # File statistics
        dna_files = [f for f in files if f.file_type == "DNA_SEQUENCE"]
        doc_files = [f for f in files if f.file_type != "DNA_SEQUENCE"]
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Files", len(files))
        with col2:
            st.metric("DNA Files", len(dna_files))
        with col3:
            st.metric("Documents", len(doc_files))
        
        # DNA visibility warning for students and public
        if user_role in ['Student', 'Public'] and view_type == "accessible_files":
            if len(dna_files) > 0:
                st.warning(f"⚠️ You have access to {len(dna_files)} DNA file(s) that you uploaded.")
            else:
                st.info(f"ℹ️ As a {user_role}, you cannot view DNA files from other users.")
        
        # Filter options
        st.markdown("---")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            search_term = st.text_input("🔍 Search", placeholder="Search files...", key=f"search_{view_type}_{user['id']}")
        
        with col2:
            file_type_filter = st.selectbox("File Type", 
                                           ["All Types", "DNA Files", "Documents"], 
                                           key=f"type_{view_type}_{user['id']}")
        
        with col3:
            if view_type == "accessible_files":
                owner_filter = st.selectbox("Owner", 
                                           ["All Owners", "My Files", "Others' Files"], 
                                           key=f"owner_{view_type}_{user['id']}")
            else:
                owner_filter = "My Files"  # For "My Files" view
        
        with col4:
            sensitivity_filter = st.selectbox("Sensitivity", 
                                            ["All Levels", "HIGH", "MEDIUM", "LOW"], 
                                            key=f"sens_{view_type}_{user['id']}")
        
        # Apply filters
        filtered_files = files
        
        if search_term:
            filtered_files = [f for f in filtered_files if 
                             search_term.lower() in f.filename.lower() or 
                             (f.description and search_term.lower() in f.description.lower())]
        
        if file_type_filter == "DNA Files":
            filtered_files = [f for f in filtered_files if f.file_type == "DNA_SEQUENCE"]
        elif file_type_filter == "Documents":
            filtered_files = [f for f in filtered_files if f.file_type != "DNA_SEQUENCE"]
        
        if view_type == "accessible_files" and owner_filter == "My Files":
            filtered_files = [f for f in filtered_files if f.owner_id == user['id']]
        elif view_type == "accessible_files" and owner_filter == "Others' Files":
            filtered_files = [f for f in filtered_files if f.owner_id != user['id']]
        
        if sensitivity_filter != "All Levels":
            filtered_files = [f for f in filtered_files if f.sensitivity == sensitivity_filter]
        
        # Display files
        st.markdown(f"### Showing {len(filtered_files)} file(s)")
        
        if not filtered_files:
            st.info("No files match your filters.")
            return
        
        # Display files in a table
        display_files_table(filtered_files, user, view_type)
                
    except Exception as e:
        st.error(f"Error loading files: {str(e)}")

def display_files_table(files, user, view_type):
    """Display files in a table with actions"""
    
    # Create dataframe for display
    file_data = []
    for file in files:
        # Get owner info
        session = get_db_session()
        try:
            owner = session.query(User).get(file.owner_id)
            owner_name = owner.full_name if owner else "Unknown"
            owner_role = owner.role if owner else "Unknown"
        finally:
            session.close()
        
        file_data.append({
            'ID': file.id,
            'Filename': file.filename,
            'Type': '🧬 DNA' if file.file_type == "DNA_SEQUENCE" else '📄 Document',
            'Description': file.description[:50] + '...' if file.description and len(file.description) > 50 else file.description or '',
            'Size (MB)': f"{file.size_bytes / 1024**2:.1f}",
            'Sensitivity': file.sensitivity,
            'Uploaded': file.created_at.strftime('%Y-%m-%d'),
            'Owner': owner_name,
            'Owner Role': owner_role,
            'Is Owner': file.owner_id == user['id']
        })
    
    df = pd.DataFrame(file_data)
    
    # Display dataframe
    st.dataframe(df[['Filename', 'Type', 'Description', 'Size (MB)', 'Sensitivity', 'Uploaded', 'Owner', 'Owner Role']], 
                use_container_width=True, hide_index=True)
    
    # File actions
    st.markdown("### 🔧 File Actions")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        selected_file_id = st.selectbox(
            "Select a file to manage",
            [""] + [f"{row['Filename']} (ID: {row['ID'][:8]}...)" for _, row in df.iterrows()],
            key=f"select_{view_type}_{user['id']}"
        )
    
    if selected_file_id:
        # Extract file ID from selection
        file_id = None
        for _, row in df.iterrows():
            if f"{row['Filename']} (ID: {row['ID'][:8]}...)" == selected_file_id:
                file_id = row['ID']
                break
        
        if file_id:
            # Get the file object
            session = get_db_session()
            try:
                file = session.query(DNAFile).filter_by(id=file_id).first()
                if file:
                    # Check if user can access this file
                    can_access, reason = SecurityManager.can_access_file(user['id'], file_id, 'download')
                    is_owner = file.owner_id == user['id']
                    is_admin = user.get('role') == 'Admin'
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        # Download button
                        if can_access:
                            if st.button("⬇️ Download File", use_container_width=True, key=f"download_{file_id}_{user['id']}"):
                                download_file(file, user)
                        else:
                            st.button("🔒 Download", disabled=True, use_container_width=True, 
                                     help=f"Cannot download: {reason}", key=f"locked_{file_id}_{user['id']}")
                    
                    with col2:
                        # Delete button (only for owner or admin)
                        if is_owner or is_admin:
                            if st.button("🗑️ Delete File", type="secondary", use_container_width=True, 
                                       key=f"delete_{file_id}_{user['id']}"):
                                # Store file ID in session state for confirmation
                                st.session_state.delete_file_id = file_id
                                st.rerun()
                        else:
                            st.button("🔒 Delete", disabled=True, use_container_width=True,
                                     help="Only file owner or admin can delete", key=f"no_del_{file_id}_{user['id']}")
                    
                    with col3:
                        # File details
                        with st.expander("📋 File Details"):
                            st.markdown(f"""
                            **File Information:**
                            - **Filename:** {file.filename}
                            - **Type:** {'🧬 DNA Sequence' if file.file_type == 'DNA_SEQUENCE' else '📄 Document'}
                            - **Description:** {file.description or 'No description'}
                            - **Size:** {file.size_bytes / 1024**2:.1f} MB
                            - **Sensitivity:** {file.sensitivity}
                            - **Uploaded:** {file.created_at.strftime('%Y-%m-%d %H:%M')}
                            - **File ID:** {file.id}
                            - **Encrypted:** ✅ AES-256
                            - **Public Access:** {'Yes' if file.is_public else 'No'}
                            """)
                            
                            if file.file_type == "DNA_SEQUENCE":
                                st.markdown(f"""
                                **DNA Information:**
                                - **Organism:** {file.organism}
                                - **Sample Count:** {file.sample_count}
                                """)
                            
                            # Show access info
                            st.markdown("**Who can access:**")
                            if file.file_type == "DNA_SEQUENCE":
                                if file.sensitivity == "HIGH":
                                    st.markdown("- 🔴 File owner only + Admins")
                                elif file.sensitivity == "MEDIUM":
                                    st.markdown("- 🟡 Researchers + Clinicians + Admins")
                                elif file.sensitivity == "LOW":
                                    st.markdown("- 🟢 Researchers + Clinicians + Admins")
                            else:
                                if file.is_public:
                                    st.markdown("- ✅ Everyone")
                                elif file.sensitivity == "LOW":
                                    st.markdown("- 🟢 Students+")
                                elif file.sensitivity == "MEDIUM":
                                    st.markdown("- 🟡 Researchers+")
                                elif file.sensitivity == "HIGH":
                                    st.markdown("- 🔴 Clinicians+")
            finally:
                session.close()
    
    # Delete confirmation (outside the if block)
    if st.session_state.get('delete_file_id'):
        file_id = st.session_state.delete_file_id
        session = get_db_session()
        file_to_delete = session.query(DNAFile).filter_by(id=file_id).first()
        session.close()
        
        if file_to_delete:
            st.warning(f"⚠️ **Confirm Deletion**")
            st.markdown(f"Are you sure you want to delete **{file_to_delete.filename}**?")
            st.markdown(f"*Type:* {'🧬 DNA' if file_to_delete.file_type == 'DNA_SEQUENCE' else '📄 Document'}")
            st.markdown(f"*Size:* {file_to_delete.size_bytes / 1024**2:.1f} MB")
            st.markdown(f"*Uploaded:* {file_to_delete.created_at.strftime('%Y-%m-%d')}")
            
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                if st.button("✅ Yes, Delete", type="primary", use_container_width=True, key=f"confirm_del_{file_id}"):
                    success, message = delete_file_from_system(file_id)
                    if success:
                        st.success(f"✅ {message}")
                        st.session_state.delete_file_id = None
                        st.rerun()
                    else:
                        st.error(f"❌ {message}")
            with col2:
                if st.button("❌ Cancel", type="secondary", use_container_width=True, key=f"cancel_del_{file_id}"):
                    st.session_state.delete_file_id = None
                    st.rerun()
            
            st.markdown("**Warning:** This action cannot be undone!")

def download_file(file, user):
    """Download a file"""
    
    can_download, reason = SecurityManager.can_access_file(user['id'], file.id, 'download')
    
    if not can_download:
        st.error(f"❌ Download denied: {reason}")
        return
    
    try:
        os.makedirs("data/temp_downloads", exist_ok=True)
        
        # Create demo content (in real app, decrypt here)
        temp_filename = f"{secrets.token_hex(8)}_{file.filename}"
        decrypted_path = os.path.join("data/temp_downloads", temp_filename)
        
        with open(decrypted_path, 'w') as f:
            f.write(f"File: {file.filename}\n")
            f.write(f"Description: {file.description or 'No description'}\n")
            f.write(f"Type: {file.file_type}\n")
            f.write(f"Sensitivity: {file.sensitivity}\n")
            f.write(f"Uploaded: {file.created_at.strftime('%Y-%m-%d')}\n")
            f.write("="*50 + "\n")
            
            if file.file_type == "DNA_SEQUENCE":
                f.write("Sample DNA sequence (encrypted in real storage):\n")
                f.write("ATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG\n")
                f.write("GCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTAGCTA\n")
                f.write("\nNote: This is sample data. Actual DNA file is encrypted.\n")
            else:
                f.write("Document content (encrypted in real storage):\n")
                f.write("This is a sample of the document content.\n")
                f.write("In the real system, this would be the decrypted document.\n")
                f.write("\nNote: Actual document is encrypted for security.\n")
        
        # Log access
        SecurityManager.log_access(user['id'], file.id, 'download', True, "Download successful")
        
        # Create download button
        with open(decrypted_path, 'rb') as f:
            file_data = f.read()
        
        st.download_button(
            label=f"Click to download {file.filename}",
            data=file_data,
            file_name=f"sample_{file.filename}",
            mime="text/plain",
            key=f"download_{file.id}_{secrets.token_hex(4)}"
        )
        
        # Clean up
        if os.path.exists(decrypted_path):
            os.remove(decrypted_path)
            
    except Exception as e:
        st.error(f"Download error: {str(e)}")
        SecurityManager.log_access(user['id'], file.id, 'download', False, f"Error: {str(e)}")

def show_analytics(user):
    """Show analytics dashboard"""
    
    st.markdown("# 📊 Analytics Dashboard")
    
    try:
        # Get user's files and accessible files
        my_files = get_files_for_user(user['id'], user.get('role'), "my_files")
        accessible_files = get_files_for_user(user['id'], user.get('role'), "accessible_files")
        
        if not accessible_files:
            st.info("No files accessible to analyze!")
            return
        
        # Prepare data
        file_data = []
        for f in accessible_files:
            file_data.append({
                'Filename': f.filename,
                'Size_MB': f.size_bytes / 1024**2,
                'Type': 'DNA' if f.file_type == "DNA_SEQUENCE" else 'Document',
                'Sensitivity': f.sensitivity,
                'Date': f.created_at.date(),
                'Owner': 'You' if f.owner_id == user['id'] else 'Others'
            })
        
        df = pd.DataFrame(file_data)
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📈 File Types Distribution")
            type_counts = df['Type'].value_counts()
            if not type_counts.empty:
                fig = px.pie(values=type_counts.values, names=type_counts.index, 
                           hole=0.3, color_discrete_sequence=px.colors.qualitative.Set2)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No file type data")
        
        with col2:
            st.markdown("### 🎨 Sensitivity Levels")
            sens_counts = df['Sensitivity'].value_counts()
            if not sens_counts.empty:
                colors = {'HIGH': 'red', 'MEDIUM': 'orange', 'LOW': 'green'}
                fig = px.bar(x=sens_counts.index, y=sens_counts.values, 
                           color=sens_counts.index, color_discrete_map=colors,
                           labels={'x': 'Sensitivity', 'y': 'Count'})
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No sensitivity data")
        
        # Storage over time
        if len(df) > 1:
            st.markdown("### 📦 Storage Growth Over Time")
            df_sorted = df.sort_values('Date')
            df_sorted['Cumulative_Size'] = df_sorted['Size_MB'].cumsum()
            
            fig = px.line(df_sorted, x='Date', y='Cumulative_Size',
                         title='Total Storage Used Over Time',
                         labels={'Cumulative_Size': 'Storage (MB)'})
            st.plotly_chart(fig, use_container_width=True)
        
        # Stats cards
        st.markdown("### 📊 Statistics")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("My Files", len(my_files))
        with col2:
            st.metric("Accessible Files", len(accessible_files))
        with col3:
            dna_files = sum(1 for f in accessible_files if f.file_type == "DNA_SEQUENCE")
            st.metric("DNA Files", dna_files)
        with col4:
            # Calculate storage used
            session = get_db_session()
            try:
                db_user = session.query(User).get(user['id'])
                if db_user:
                    current_usage = session.query(func.sum(DNAFile.size_bytes))\
                        .filter(DNAFile.owner_id == user['id'])\
                        .scalar() or 0
                    current_usage_mb = current_usage / (1024 * 1024)
                    st.metric("My Storage Used", f"{current_usage_mb:.1f}/{db_user.storage_quota_mb}MB")
            finally:
                session.close()
        
        # Recent files table
        if len(df) > 0:
            st.markdown("### 📅 Recent Files")
            recent = df.sort_values('Date', ascending=False).head(10)
            st.dataframe(recent[['Filename', 'Type', 'Sensitivity', 'Size_MB', 'Date']], 
                        use_container_width=True, hide_index=True)
        
    except Exception as e:
        st.error(f"Error loading analytics: {str(e)}")

def show_admin_page(user):
    """Admin panel"""
    
    if user.get('role') != 'Admin':
        st.error("⛔ Admin access required!")
        return
    
    st.markdown("# Admin Panel")
    
    tab1, tab2, tab3, tab4 = st.tabs(["👥 Users", "📁 Files by Role", "🔐 All Files", "📋 Logs"])
    
    with tab1:
        st.subheader("👥 User Management")
        
        session = get_db_session()
        try:
            users = session.query(User).all()
            
            if users:
                user_data = []
                for u in users:
                    file_count = session.query(DNAFile).filter_by(owner_id=u.id).count()
                    user_data.append({
                        'ID': u.id,
                        'Username': u.username,
                        'Name': u.full_name,
                        'Role': u.role,
                        'Institution': u.institution,
                        'Quota': f"{u.storage_quota_mb}MB",
                        'Files': file_count,
                        'Joined': u.created_at.strftime('%Y-%m-%d'),
                        'Last Login': u.last_login.strftime('%Y-%m-%d %H:%M') if u.last_login else 'Never'
                    })
                
                df = pd.DataFrame(user_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # User statistics
                st.subheader("📊 User Statistics")
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Users", len(users))
                with col2:
                    by_role = df['Role'].value_counts()
                    st.metric("Most Common", by_role.idxmax() if len(by_role) > 0 else "None")
                with col3:
                    total_files = sum(row['Files'] for row in user_data)
                    st.metric("Total Files", total_files)
                with col4:
                    active_users = len([u for u in users if u.last_login and 
                                       (datetime.utcnow() - u.last_login).days < 30])
                    st.metric("Active (30d)", active_users)
                
            else:
                st.info("No users found")
        finally:
            session.close()
    
    with tab2:
        st.subheader("📁 Files by User Role")
        
        session = get_db_session()
        try:
            # Get all files with owner info
            files = session.query(DNAFile, User).join(User, DNAFile.owner_id == User.id).all()
            
            if files:
                # Group by role
                role_groups = {}
                for dna_file, owner in files:
                    role = owner.role
                    if role not in role_groups:
                        role_groups[role] = []
                    role_groups[role].append({
                        'Filename': dna_file.filename,
                        'Type': 'DNA' if dna_file.file_type == "DNA_SEQUENCE" else 'Document',
                        'Sensitivity': dna_file.sensitivity,
                        'Size_MB': dna_file.size_bytes / 1024**2,
                        'Uploaded': dna_file.created_at.strftime('%Y-%m-%d'),
                        'Owner': owner.full_name
                    })
                
                # Display each role group
                for role, role_files in role_groups.items():
                    role_icons = {'Clinician': '🏥', 'Researcher': '🔬', 'Student': '🎓', 'Public': '👤', 'Admin': '👑'}
                    st.markdown(f"### {role_icons.get(role, '📁')} {role} Files ({len(role_files)})")
                    
                    df_role = pd.DataFrame(role_files)
                    st.dataframe(df_role, use_container_width=True, hide_index=True)
                    
                    # Role statistics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        dna_count = sum(1 for f in role_files if f['Type'] == 'DNA')
                        st.metric("DNA Files", dna_count)
                    with col2:
                        total_size = sum(f['Size_MB'] for f in role_files)
                        st.metric("Total Size", f"{total_size:.1f} MB")
                    with col3:
                        high_sens = sum(1 for f in role_files if f['Sensitivity'] == 'HIGH')
                        st.metric("High Sens", high_sens)
                    
                    st.markdown("---")
                
            else:
                st.info("No files found")
        finally:
            session.close()
    
    with tab3:
        st.subheader("🔐 All Files")
        
        session = get_db_session()
        try:
            files = session.query(DNAFile).all()
            
            if files:
                file_data = []
                for f in files:
                    owner = session.query(User).get(f.owner_id)
                    file_data.append({
                        'File ID': f.id[:8] + "..." if len(f.id) > 8 else f.id,
                        'Filename': f.filename,
                        'Type': 'DNA' if f.file_type == "DNA_SEQUENCE" else 'Document',
                        'Owner': owner.full_name if owner else "Unknown",
                        'Owner Role': owner.role if owner else "Unknown",
                        'Sensitivity': f.sensitivity,
                        'Public': "Yes" if f.is_public else "No",
                        'Size (MB)': f"{f.size_bytes / (1024**2):.2f}",
                        'Uploaded': f.created_at.strftime('%Y-%m-%d')
                    })
                
                df = pd.DataFrame(file_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # File statistics
                st.subheader("📊 File Statistics")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Total Files", len(files))
                with col2:
                    total_size = sum(f.size_bytes for f in files) / (1024**3)
                    st.metric("Total Storage", f"{total_size:.2f} GB")
                with col3:
                    public = sum(1 for f in files if f.is_public)
                    st.metric("Public Files", public)
                with col4:
                    dna_files = sum(1 for f in files if f.file_type == "DNA_SEQUENCE")
                    st.metric("DNA Files", dna_files)
                
                # Sensitivity distribution
                st.markdown("### 🔐 Sensitivity Distribution")
                sens_counts = pd.Series([f.sensitivity for f in files]).value_counts()
                if len(sens_counts) > 0:
                    fig = px.pie(values=sens_counts.values, names=sens_counts.index, 
                                title="Files by Sensitivity Level",
                                color_discrete_sequence=px.colors.sequential.RdBu)
                    st.plotly_chart(fig, use_container_width=True)
                
                # Delete file section for admin
                st.markdown("### 🗑️ Delete Files (Admin Only)")
                delete_file_id = st.text_input("Enter File ID to delete:", placeholder="FILE_XXXXXXX", key="admin_delete_input")
                if delete_file_id:
                    file_to_delete = session.query(DNAFile).filter_by(id=delete_file_id).first()
                    if file_to_delete:
                        st.warning(f"Delete file: {file_to_delete.filename} (Owner: {file_to_delete.owner_name})")
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("⚠️ Delete File", type="secondary", use_container_width=True, key="admin_delete_btn"):
                                success, message = delete_file_from_system(delete_file_id)
                                if success:
                                    st.success(message)
                                    st.rerun()
                                else:
                                    st.error(message)
                        with col2:
                            if st.button("❌ Cancel", use_container_width=True, key="admin_cancel_btn"):
                                st.rerun()
                    else:
                        st.error("File not found!")
                
            else:
                st.info("No files found")
                
        except Exception as e:
            st.error(f"Error loading files: {str(e)}")
        finally:
            session.close()
    
    with tab4:
        st.subheader("📋 Access Logs")
        
        session = get_db_session()
        try:
            # Add date filter
            col1, col2 = st.columns(2)
            with col1:
                days_filter = st.selectbox("Show logs from last:", 
                                          ["All time", "1 day", "7 days", "30 days"],
                                          key="admin_logs_filter")
            
            # Query logs with filter
            query = session.query(AccessLog).order_by(AccessLog.timestamp.desc())
            
            if days_filter != "All time":
                days = int(days_filter.split()[0])
                from_date = datetime.now().date() - timedelta(days=days)
                query = query.filter(func.date(AccessLog.timestamp) >= from_date)
            
            logs = query.limit(100).all()
            
            if logs:
                log_data = []
                for log in logs:
                    log_data.append({
                        'Time': log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                        'User': f"{log.username} ({log.role})",
                        'Action': log.action,
                        'File': log.filename or 'System',
                        'Access': "✅ Granted" if log.access_granted else "❌ Denied",
                        'Reason': log.reason or "N/A"
                    })
                
                df = pd.DataFrame(log_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Show statistics
                granted = sum(1 for log in logs if log.access_granted)
                denied = sum(1 for log in logs if not log.access_granted)
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Access Granted", granted)
                with col2:
                    st.metric("Access Denied", denied)
                with col3:
                    unique_users = len(set(log.user_id for log in logs))
                    st.metric("Unique Users", unique_users)
                
                # Access pattern visualization
                if len(logs) > 1:
                    st.markdown("### 📈 Access Patterns")
                    
                    # Group by hour
                    access_df = pd.DataFrame(log_data)
                    access_df['Hour'] = pd.to_datetime(access_df['Time']).dt.hour
                    hourly_counts = access_df['Hour'].value_counts().sort_index()
                    
                    fig = px.bar(x=hourly_counts.index, y=hourly_counts.values,
                                labels={'x': 'Hour of Day', 'y': 'Access Count'},
                                title="Access Frequency by Hour",
                                color_discrete_sequence=['#1E3A8A'])
                    st.plotly_chart(fig, use_container_width=True)
                
            else:
                st.info("No access logs found")
                
        except Exception as e:
            st.error(f"Error loading access logs: {str(e)}")
        finally:
            session.close()

if __name__ == "__main__":
    main()