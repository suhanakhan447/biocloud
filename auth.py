# auth.py
from database import SessionLocal, User
from datetime import datetime
import streamlit as st

def login_user(username, password):
    """Authenticate user and return user data as dictionary"""
    session = SessionLocal()
    
    try:
        user = session.query(User).filter_by(username=username, is_active=True).first()
        
        if user and user.check_password(password):
            # Convert user object to dictionary BEFORE closing session
            user_dict = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'full_name': user.full_name,
                'role': user.role,
                'institution': user.institution,
                'department': user.department or '',
                'max_sensitivity': user.max_sensitivity_allowed,
                'storage_quota_mb': user.storage_quota_mb
            }
            
            # Update last login in a separate session
            update_session = SessionLocal()
            try:
                db_user = update_session.query(User).get(user.id)
                if db_user:
                    db_user.last_login = datetime.utcnow()
                    update_session.commit()
            finally:
                update_session.close()
            
            return user_dict
        else:
            return None
            
    except Exception as e:
        print(f"Login error: {e}")
        return None
    finally:
        session.close()

def logout_user():
    """Logout current user - clears session state"""
    # This is handled in app.py session state
    pass

def get_current_user():
    """Get current user info from session state"""
    if 'user' in st.session_state:
        return st.session_state.user
    return None