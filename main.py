# ============================================================
# RISA Framework Contracts Portal - Enhanced Main Orchestrator
# ============================================================

import streamlit as st
import time
import pandas as pd

# Import modules
import config
import auth
from auth import require_roles, update_user_password
import db
import ui

# ============================================================
# 1) PAGE SETUP & INITIALIZATION
# ============================================================
config.setup_page()           # Streamlit page config
config.init_session_state()   # Initialize session state
db.ensure_tables()            # Ensure database tables exist

# Apply global premium theme
ui.apply_premium_dashboard_theme()

# ============================================================
# 2) AUTHENTICATION - LOGIN CHECK
# ============================================================
if "auth" not in st.session_state:
    # Show loading state
    with st.spinner("Loading RISA Government Portal..."):
        time.sleep(0.3)
    
    # Render premium header
    config.show_header()
  
    # Show login form
    login_successful = ui.show_login_form()
    if login_successful:
        st.rerun()
    else:   
        st.stop()
else:
    # User is authenticated - show premium header
    config.show_header()

# ============================================================
# 3) GET AUTH INFO & RENDER SIDEBAR
# ============================================================
auth_info = st.session_state["auth"]
selected_page = ui.render_sidebar(auth_info)

# ============================================================
# 4) PAGE ROUTING WITH ENHANCED DASHBOARD
# ============================================================
if selected_page == "📊 Executive Dashboard":
    # Show main dashboard
    ui.show_dashboard()

elif selected_page == "📝 Add New Contract":
    ui.show_add_contract(auth_info)

elif selected_page == "🔑 Change Password":
    st.markdown("## 🔑 Change Password")
    require_roles(["ADMIN", "MANAGER", "VIEWER"])
    
    with st.form("change_password_form"):
        old_pw = st.text_input("Current Password", type="password")
        new_pw = st.text_input("New Password", type="password")
        confirm_pw = st.text_input("Confirm New Password", type="password")
        submit = st.form_submit_button("Update Password")
        
        if submit:
            # Password validation logic
            if not all([old_pw, new_pw, confirm_pw]):
                st.error("All fields are required.")
            elif new_pw != confirm_pw:
                st.error("New password and confirmation do not match.")
            else:
                from db import get_user_by_email
                user_record = get_user_by_email(auth_info["email"])
                
                if user_record is None:
                    st.error("User not found.")
                else:
                    import bcrypt
                    if not bcrypt.checkpw(old_pw.encode(), user_record["password_hash"].encode()):
                        st.error("Current password is incorrect.")
                    else:
                        pw_error = auth.password_policy(new_pw)
                        if pw_error:
                            st.error(pw_error)
                        else:
                            update_user_password(user_record["user_id"], new_pw, auth_info["email"])
                            st.success("Password updated successfully.")

elif selected_page == "👥 User Management":
    ui.show_create_user(auth_info)

else:
    st.warning("Please select a valid option from the sidebar.")

# ============================================================
# 5) FOOTER & REAL-TIME INDICATOR
# ============================================================
st.markdown("---")
st.markdown(f"""
<div style="
    display: flex;
    justify-content: space-between;
    align-items: center;
    color: #64748B;
    font-size: 14px;
    padding: 10px 0;
    font-weight: bold;
">
    <div>
        🇷🇼 RISA Framework Contracts Portal • National Digital Governance
    </div>
    <div style="
        background: #10B981;
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
    ">
        ⚡ Live • Updated: {pd.Timestamp.now().strftime('%H:%M:%S')}
    </div>
</div>
""", unsafe_allow_html=True)