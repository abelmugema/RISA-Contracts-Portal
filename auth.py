"""
RISA Framework Contracts Portal (Secure + Executive Dashboard)
GOVERNMENT-GRADE AUTHENTICATION MODULE

Responsibilities:
- Secure login/logout with RBAC enforcement
- Password update with policy enforcement
- Role-based access control (ADMIN / MANAGER / VIEWER)
- Integration with audit logging

Author: RISA IT Team (Refactored by Abel's Consultant)
"""

from typing import List, Optional
import bcrypt
import streamlit as st
import time

# Import database helpers
from db import get_user_by_email, get_user_roles, log_audit, get_conn


# ============================================================
# 1) LOGIN FUNCTION
# ============================================================
def login_user(email: str, password: str) -> tuple[bool, str]:
    """
    Authenticate a user and store session information.

    Args:
        email (str): User email
        password (str): Plain-text password

    Returns:
        tuple: (success: bool, message: str)
    """
    user_record = get_user_by_email(email)
    if not user_record:
        return False, "User not found."

    # Convert DB dict record for session
    user = {
        "user_id": user_record["user_id"],
        "email": user_record["email"],
        "full_name": user_record["full_name"],
        "password_hash": user_record["password_hash"],
        "active": user_record["active"],
        "roles": get_user_roles(user_record["user_id"])
    }

    if not user["active"]:
        return False, "Account is deactivated. Contact administrator."

    if not bcrypt.checkpw(password.encode("utf-8"), user["password_hash"].encode("utf-8")):
        # Optional: log failed login attempt
        log_audit("LOGIN_FAILED", "Users", user["user_id"], email, {"reason": "Invalid password"})
        return False, "Invalid password."

    # SUCCESS: store auth info in session
    st.session_state.auth = {
        "user_id": user["user_id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "roles": user["roles"],
        "last_active": time.time()  # for session timeout tracking
    }

    # Log login success
    log_audit(
        action_type="LOGIN_SUCCESS",
        table="Users",
        record_id=user["user_id"],
        action_by=user["email"],
        details={"message": "User logged in successfully"}
    )

    return True, "Login successful."


# ============================================================
# 2) LOGOUT FUNCTION
# ============================================================
def logout_user():
    """
    Logout current user and clear session.
    Records the logout event in the audit trail.
    """
    auth = st.session_state.get("auth")
    if auth:
        log_audit(
            action_type="LOGOUT",
            table="Users",
            record_id=auth["user_id"],
            action_by=auth["email"],
            details={"message": "User logged out"}
        )

    # Clear session
    if "auth" in st.session_state:
        del st.session_state["auth"]


# ============================================================
# 3) ROLE-BASED ACCESS CONTROL (RBAC)
# ============================================================
def require_roles(allowed: List[str]):
    """
    Enforce role-based access for the current page or action.

    Args:
        allowed (List[str]): Roles allowed to access
    """
    auth = st.session_state.get("auth")
    if not auth:
        st.error("Access denied: please login first.")
        st.stop()

    user_roles = set(auth.get("roles", []))
    if not user_roles.intersection(set(allowed)):
        st.error("Access denied: insufficient permissions.")
        st.stop()


# ============================================================
# 4) PASSWORD POLICY
# ============================================================
def password_policy(pw: str) -> Optional[str]:
    """
    Enforce strong password rules.

    Rules:
        - Minimum 8 characters
        - At least one letter
        - At least one number

    Args:
        pw (str): Password string

    Returns:
        Optional[str]: Error message if invalid, None if valid
    """
    if len(pw) < 8:
        return "Password must be at least 8 characters."
    if not any(c.isalpha() for c in pw):
        return "Password must contain at least one letter."
    if not any(c.isdigit() for c in pw):
        return "Password must contain at least one number."
    return None


# ============================================================
# 5) UPDATE USER PASSWORD
# ============================================================
def update_user_password(user_id: int, new_password: str, action_by: str):
    """
    Update the password for a user securely and log audit.

    Args:
        user_id (int): ID of user to update
        new_password (str): New plain-text password
        action_by (str): User performing the action (audit)
    """
    # Enforce password policy
    policy_error = password_policy(new_password)
    if policy_error:
        raise ValueError(policy_error)

    # Hash the password
    pw_hash = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    conn = get_conn()
    cur = conn.cursor()

    # Update password and updated timestamp
    cur.execute(
        "UPDATE dbo.Users SET PasswordHash=?, UpdatedAt=GETDATE() WHERE UserID=?",
        pw_hash, user_id
    )
    conn.commit()

    # Log audit
    log_audit(
        action_type="PASSWORD_CHANGED",
        table="Users",
        record_id=user_id,
        action_by=action_by,
        details={"changed_by": action_by}
    )


# ============================================================
# 6) SESSION TIMEOUT (Optional Helper)
# ============================================================
def enforce_session_timeout(timeout_seconds: int = 1800):
    """
    Auto-logout user after inactivity.

    Args:
        timeout_seconds (int): Timeout in seconds (default 30 min)
    """
    if "auth" in st.session_state:
        last_active = st.session_state.auth.get("last_active", time.time())
        if (time.time() - last_active) > timeout_seconds:
            logout_user()
            st.warning("Session timed out due to inactivity. Please log in again.")
            st.rerun()
        else:
            st.session_state.auth["last_active"] = time.time()
