"""
RISA Framework Contracts Portal – UI Module (Refactored)
-----------------------------------------------------------
Handles all Streamlit layouts, dashboards, forms, and sidebar navigation.

Author: RISA IT Team (Refactored by Abel's Consultant)
"""

from datetime import date, timedelta
import streamlit as st  # type: ignore
import pandas as pd
try:
    import plotly.express as px  # type: ignore
except Exception:
    px = None  # plotly not available; use Streamlit fallbacks
import secrets
import re

# Import auth and db functions
from auth import require_roles, login_user, logout_user, password_policy, enforce_session_timeout
from db import (
    load_contracts,
    is_duplicate,
    insert_contract,
    admin_create_user,
    admin_set_active
)

# ======================================================
# Header
# ======================================================
def render_header():
    """
    Render the official RISA portal header with branding and tagline.
    """
    st.markdown(
        """
        <style>
        .risa-header {
            background: linear-gradient(90deg, #0B1F33, #123B63);
            padding: 26px 34px;
            border-radius: 14px;
            margin-bottom: 20px;
            box-shadow: 0 4px 18px rgba(0,0,0,0.25);
        }
        .risa-title { color: #FFFFFF; font-size: 30px; font-weight: 900; }
        .risa-subtitle { color: #D6E4F0; font-size: 18px; }
        .risa-tagline { color: #A9C4DC; font-size: 13px; }
        </style>

        <div class="risa-header">
            <div class="risa-title">RISA Framework Contracts Management Portal</div>
            <div class="risa-subtitle">National Oversight of Framework Agreements</div>
            <div class="risa-tagline">
                Rwanda Information Society Authority • Digital Governance • Accountability
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

# ======================================================
# Sidebar Navigation
# ======================================================
def render_sidebar(auth: dict) -> str:
    """
    Render sidebar navigation and return selected page.
    """
    enforce_session_timeout()  # auto logout after inactivity

    with st.sidebar:
        st.image("risa_logo.png", width=200)  # add RISA logo
    
        st.markdown("### RISA Contracts Portal")

        st.info(
            f"**User:** {auth['full_name']}\n\n"
            f"**Role(s):** {', '.join(auth['roles'])}"
        )

        if st.button("Logout"):
            logout_user()
            st.rerun()

        menu = ["📊 Dashboard", "Change Password"]

        if set(auth["roles"]) & {"ADMIN", "MANAGER"}:
            menu.append("Add Contract")

        if "ADMIN" in auth["roles"]:
            menu.append("👥 Create User")

        return st.radio("Navigation", menu)


# ======================================================
# Login UI
# ======================================================
def show_login_form():
    """
    Render login form and authenticate user.
    Returns True if login successful.
    """
    st.markdown("## Secure Login")
    st.caption("Authorized Government Access Only")

    with st.form("login_form"):
        email = st.text_input("Email", placeholder="user@gov.rw")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")

        if submit:
            if not email or not password:
                st.error("Please provide both email and password.")
                return False

            success, message = login_user(email, password)
            if success:
                st.success(message)
                return True
            else:
                st.error(message)
                return False

    return False


# ======================================================
# Executive Dashboard
# ======================================================
def show_dashboard():
    require_roles(["ADMIN", "MANAGER", "VIEWER"])
    df = load_contracts()

    st.markdown("## 📊 Executive Dashboard")

    # ---------- KPIs ----------
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Contracts", len(df))
    k2.metric("Active", (df["Status"] == "ACTIVE").sum())
    k3.metric("Due ≤ 30 Days", df["Status"].isin(["DUE_30_DAYS", "DUE_10_DAYS"]).sum())
    k4.metric("Due ≤ 10 Days", (df["Status"] == "DUE_10_DAYS").sum())
    k5.metric("Expired", (df["Status"] == "EXPIRED").sum())

    st.divider()

    # ---------- Priority Follow-up ----------
    st.markdown("### Priority Follow-Up (Next 60 Days)")
    due = df[df["DaysLeft"].between(0, 60)].sort_values(by=["DaysLeft"])
    st.dataframe(
        due[[
            "ContractTitle", "Supplier", "ContractExpirationDate",
            "DaysLeft", "ContractManager", "Status"
        ]],
        use_container_width=True,
        hide_index=True
    )

    st.divider()

     # ------------------ CHARTS ------------------
    c1, c2 = st.columns([2, 3])

    # ---- Supplier Concentration ----
    with c1:
        st.markdown("### Supplier Concentration")
        sup = (
            df
            .groupby("Supplier", as_index=False)
            .agg(Contracts=("ContractID", "count"))
            .sort_values("Contracts", ascending=False)
        )
        # Use plotly if available, otherwise fall back to Streamlit's bar_chart
        if px:
            fig_bar = px.bar(sup, x="Supplier", y="Contracts", text="Contracts")
            fig_bar.update_layout(
                height=360,
                margin=dict(t=40, b=40, l=20, r=20),
                xaxis_title=None,
                yaxis_title="Number of Contracts",
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.bar_chart(sup.set_index("Supplier")["Contracts"])

    # ---- Renewal Risk ----
    with c2:
        st.markdown("### Renewal Risk by Status")
        status_counts = (
            df.groupby("Status")["ContractID"]
            .count()
            .reset_index(name="Count")
        )
        risk_colors = {
            "ACTIVE": "#28A745",
            "DUE_30_DAYS": "#FFC107",
            "DUE_10_DAYS": "#FD7E14",
            "EXPIRED": "#DC3545",
        }
        # Use plotly if available, otherwise show a simple bar chart as fallback
        if px:
            fig_pie = px.pie(
                status_counts,
                names="Status",
                values="Count",
                color="Status",
                color_discrete_map=risk_colors,
                hole=0.35,
            )
            fig_pie.update_layout(
                height=360,
                margin=dict(t=40, b=40, l=20, r=20),
                legend_title_text="Contract Status",
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.bar_chart(status_counts.set_index("Status")["Count"])

    st.divider()
# ===========================
    # GOVERNANCE FULL REGISTER BUTTON
    # ===========================
    btn_col1, btn_col2, btn_col3 = st.columns([3, 2, 3])
    with btn_col2:
        if st.button("📋 Click to view full register", use_container_width=True):
            st.session_state.show_full_register = not st.session_state.show_full_register

    if st.session_state.show_full_register:
        st.markdown("### 📑 Click to view full register")
        st.caption(
            "Complete contractual register for audit, compliance, and executive oversight."
        )

        st.dataframe(
            df.sort_values("ContractExpirationDate")[
                [
                    "ContractID",
                    "ContractTitle",
                    "Supplier",
                    "ContractSigningDate",
                    "ContractExpirationDate",
                    "ContractManager",
                    "ContractManagerEmail",
                    "Status",
                    "CreatedAt",
                    "UpdatedAt",
                ]
            ],
            use_container_width=True,
            height=450,
            hide_index=True,
        )

# ======================================================
# Add Contract
# ======================================================
def show_add_contract(auth: dict):
    require_roles(["ADMIN", "MANAGER"])

    st.markdown("## 📝 Add New Framework Contract")

    with st.form("add_contract"):
        title = st.text_input("Contract Title *")
        supplier = st.text_input("Supplier *")
        signing = st.date_input("Signing Date", value=date.today())
        expiry = st.date_input("Expiration Date *", value=date.today() + timedelta(days=365))
        manager = st.text_input("Contract Manager *")
        email = st.text_input("Manager Email *")
        notes = st.text_area("Notes")

        submitted = st.form_submit_button("Save Contract")

        if submitted:
            if not all([title, supplier, manager, email]):
                st.error("Please fill all required fields.")
            elif not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                st.error("Invalid email format.")
            elif expiry < signing:
                st.error("Expiration date cannot be earlier than signing date.")
            elif is_duplicate(title, supplier, expiry):
                st.warning("Duplicate contract detected.")
            else:
                cid = insert_contract(
                    {
                        "ContractTitle": title.strip(),
                        "Supplier": supplier.strip(),
                        "ContractSigningDate": signing,
                        "ContractExpirationDate": expiry,
                        "ContractManager": manager.strip(),
                        "ContractManagerEmail": email.strip(),
                        "Notes": notes.strip() if notes else None,
                    },
                    action_by=auth["email"]
                )
                st.success(f"Contract saved successfully (ID: {cid})")


# ======================================================
# ADMIN – Create User
# ======================================================
def show_create_user(auth: dict):
    require_roles(["ADMIN"])

    st.markdown("## 👥 User Administration")

    with st.form("create_user"):
        full_name = st.text_input("Full Name *")
        email = st.text_input("Email *")
        role = st.selectbox("Role", ["VIEWER", "MANAGER", "ADMIN"])
        password = st.text_input("Temporary Password *", type="password",
                                 placeholder="Auto-generate if left blank")
        submit = st.form_submit_button("Create User")

        if submit:
            if not full_name or not email:
                st.error("All fields are required.")
                return

            # Validate password
            if not password:
                # Auto-generate secure password
                password = secrets.token_urlsafe(12)
                st.info(f"Generated temporary password: {password}")

            policy_error = password_policy(password)
            if policy_error:
                st.error(policy_error)
                return

            # Hash password before storing
            import bcrypt
            password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

            # Insert user
            user_id = admin_create_user(
                email=email.strip(),
                full_name=full_name.strip(),
                password_hash=password_hash,
                role=role,
                created_by=auth["email"]
            )
            st.success(f"User created successfully (ID: {user_id})")
