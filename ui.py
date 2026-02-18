"""
RISA Framework Contracts Portal 
-----------------------------------------------------------
Handles all Streamlit layouts, dashboards, forms, and sidebar navigation.

Author: RISA IT Team 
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
# Login UI - MOVE TO TOP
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

def apply_premium_dashboard_theme():
    """
    Premium government dashboard theme - FIXED for KPI label visibility
    """
    st.markdown("""
    <style>
    /* =========================================================
       PREMIUM DASHBOARD THEME - FIXED KPI LABELS
       ========================================================= */
    
    /* FIX KPI METRIC LABELS - Most Important Fix */
    [data-testid="stMetricLabel"] > div {
        color: #0B1F33 !important;
        font-weight: 700 !important;
        font-size: 14px !important;
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    [data-testid="stMetricLabel"] p {
        color: #0B1F33 !important;
        opacity: 1 !important;
    }
    
    /* KPI VALUE - Gradient text */
    [data-testid="stMetricValue"] > div {
        background: linear-gradient(90deg, #0B1F33, #0B5ED7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-size: 32px !important;
        font-weight: 800 !important;
    }
    
    /* KPI CONTAINER */
    [data-testid="metric-container"] {
        background: linear-gradient(145deg, #FFFFFF, #F8FAFC);
        border-radius: 16px;
        padding: 20px !important;
        border: 1px solid #E2E8F0;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        margin-bottom: 10px;
    }
    
    /* Make sure KPI delta (percentage) is visible */
    [data-testid="stMetricDelta"] > div {
        color: #10B981 !important;
        font-weight: 600 !important;
    }
    
    [data-testid="stMetricDelta"] svg {
        color: #10B981 !important;
    }
    
    /* MAIN CONTENT AREA - Ensure text is visible */
    .main .block-container {
        color: #0B1F33 !important;
    }
    
    .main h1, .main h2, .main h3, .main h4 {
        color: #0B1F33 !important;
    }
    
    /* Fix Streamlit's default metric styling */
    div[data-testid="metric-container"] > div[data-testid="stMetricLabel"] {
        opacity: 1 !important;
        visibility: visible !important;
    }
    
    div[data-testid="metric-container"] > div[data-testid="stMetricLabel"] > div {
        color: #0B1F33 !important;
        font-size: 14px;
        font-weight: 600;
        opacity: 1 !important;
    }
    
    /* Additional fix for metric containers */
    .stMetric {
        background: white;
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
    """, unsafe_allow_html=True)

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
    Premium sidebar with user profile
    """
    enforce_session_timeout()
    
    with st.sidebar:
          # User Profile Card - SIMPLE & CLEAN FIX
        role_badges = ""
        color_map = {"ADMIN": "#EF4444", "MANAGER": "#F59E0B", "VIEWER": "#10B981"}
        
        for role in auth["roles"]:
            role_badges += f'<span style="background:{color_map.get(role,"#6B7280")};color:white;padding:4px 12px;border-radius:20px;font-size:11px;font-weight:600;margin:0 6px 6px 0;display:inline-block;">{role}</span>'
        
        profile_html = f"""
<div style="
    background: linear-gradient(145deg,#0F2A47,#123B63);
    padding:22px;
    border-radius:18px;
    margin-bottom:26px;
    box-shadow: 0 15px 30px rgba(0,0,0,0.35);
    border:1px solid rgba(255,255,255,0.08);
">
    <div style="display:flex;align-items:center;gap:14px;margin-bottom:16px;">
        <div style="
            width:54px;height:54px;
            background:linear-gradient(135deg,#0B5ED7,#38BDF8);
            border-radius:50%;
            display:flex;align-items:center;justify-content:center;
            color:white;font-weight:800;font-size:20px;
            box-shadow:0 6px 15px rgba(0,0,0,0.3);
        ">
            {auth['full_name'][0].upper()}
        </div>
        <div>
            <div style="color:white;font-weight:700;font-size:17px;">
                {auth['full_name']}
            </div>
            <div style="color:#A9C4DC;font-size:13px;">
                {auth['email']}
            </div>
        </div>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:6px;">
        {role_badges}
    </div>
</div>
"""

        
        st.markdown(profile_html, unsafe_allow_html=True)
        
        # Navigation Menu - Streamlined Government Interface
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, rgba(11, 31, 51, 0.8), rgba(18, 59, 99, 0.8));
            padding: 16px;
            border-radius: 12px;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
        ">
            <h3 style="color: white; margin: 0; font-size: 16px; font-weight: 600; display: flex; align-items: center; gap: 8px;">
                <span style="background: #0088CE; width: 24px; height: 24px; border-radius: 6px; display: flex; align-items: center; justify-content: center;">⚡</span>
                 CONTROL CENTER
            </h3>
        </div>
        """, unsafe_allow_html=True)
        
        menu_items = []
        
        # Always available
        menu_items.append("📊 Executive Dashboard")
        
        # ADMIN & MANAGER only
        if set(auth["roles"]) & {"ADMIN", "MANAGER"}:
            menu_items.append("📝 Add New Contract")
        
        # ADMIN only
        if "ADMIN" in auth["roles"]:
            menu_items.append("👥 User Management")
        
        # All authenticated users
        menu_items.append("🔑 Change Password")
        
        # Enhanced navigation with visual feedback
        if "active_page" not in st.session_state:
            st.session_state.active_page = menu_items[0]

        selected = None

        for item in menu_items:
            is_active = st.session_state.active_page == item
    
            if st.button(
               item,
               use_container_width=True,
               type="primary" if is_active else "secondary"
        ):
               st.session_state.active_page = item
               selected = item

        if selected is None:
           selected = st.session_state.active_page

        
        # Add visual indicator for active page
        st.markdown("""
        <style>
        /* Enhanced navigation styling */
        div[role="radiogroup"] {
            background: rgba(255, 255, 255, 0.03);
            border-radius: 12px;
            padding: 8px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        
        div[role="radiogroup"] label {
            background: rgba(255, 255, 255, 0.05) !important;
            border: 1px solid rgba(255, 255, 255, 0.1) !important;
            border-radius: 10px !important;
            margin-bottom: 8px !important;
            transition: all 0.3s ease !important;
            backdrop-filter: blur(10px);
        }
        
        div[role="radiogroup"] label:hover {
            background: rgba(56, 189, 248, 0.15) !important;
            border: 1px solid rgba(56, 189, 248, 0.3) !important;
            transform: translateX(6px) !important;
        }
        
        div[role="radiogroup"] input:checked + div {
            background: linear-gradient(135deg, #0B5ED7, #38BDF8) !important;
            color: white !important;
            border: 1px solid rgba(56, 189, 248, 0.5) !important;
            box-shadow: 0 8px 24px rgba(11, 94, 215, 0.3) !important;
        }
        </style>
        """, unsafe_allow_html=True)

        # Logout button
        st.markdown(
            "<hr style='margin:8px 0;border-color:rgba(255,255,255,0.08);'>",
            unsafe_allow_html=True
        )
        if st.button(
            "🚪 Logout",
            use_container_width=True,
            type="primary"
        ):
            logout_user()
            st.rerun()
  
    return selected if selected is not None else menu_items[0]

# ======================================================
# Executive Dashboard
# ======================================================
def show_dashboard():
    require_roles(["ADMIN", "MANAGER", "VIEWER"])
    df = load_contracts()
    
    # Apply premium theme
    apply_premium_dashboard_theme()
    
   
    
    # ============ STRATEGIC RISK KPIs ============
    st.markdown("### 🚨 Strategic Risk Indicators")
    st.caption("Priority monitoring metrics requiring attention")
    
    # Calculate metrics
    total_contracts = len(df)
    critical_count = (df["Status"] == "DUE_30_DAYS").sum()
    due_60_count = df["Status"].isin(["DUE_60_DAYS", "DUE_30_DAYS"]).sum()
    expired_count = (df["Status"] == "EXPIRED").sum()
    renewal_burden = (due_60_count / total_contracts * 100) if total_contracts > 0 else 0
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div style="
            background: white;
            border-radius: 12px;
            padding: 20px;
            border-top: 4px solid #EF4444;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            text-align: center;
        ">
            <div style="color: #64748B; font-size: 14px; font-weight: 600; margin-bottom: 8px;">
                🔴 Critical Risk
            </div>
            <div style="color: #0B1F33; font-size: 32px; font-weight: 800;">
                {critical_count}
            </div>
            <div style="color: #EF4444; font-size: 14px; font-weight: 600;">
                Contracts ≤30 Days
            </div>
            <div style="
                background: #FEF2F2;
                padding: 4px 8px;
                border-radius: 6px;
                margin-top: 8px;
                font-size: 12px;
                color: #991B1B;
            ">
                Requires immediate action
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div style="
            background: white;
            border-radius: 12px;
            padding: 20px;
            border-top: 4px solid #F59E0B;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            text-align: center;
        ">
            <div style="color: #64748B; font-size: 14px; font-weight: 600; margin-bottom: 8px;">
                🟡 Medium Risk
            </div>
            <div style="color: #0B1F33; font-size: 32px; font-weight: 800;">
                {due_60_count}
            </div>
            <div style="color: #F59E0B; font-size: 14px; font-weight: 600;">
                Contracts ≤60 Days
            </div>
            <div style="
                background: #FFFBEB;
                padding: 4px 8px;
                border-radius: 6px;
                margin-top: 8px;
                font-size: 12px;
                color: #92400E;
            ">
                Review required this week
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div style="
            background: white;
            border-radius: 12px;
            padding: 20px;
            border-top: 4px solid #6B7280;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            text-align: center;
        ">
            <div style="color: #64748B; font-size: 14px; font-weight: 600; margin-bottom: 8px;">
                ⚫ Compliance Gap
            </div>
            <div style="color: #0B1F33; font-size: 32px; font-weight: 800;">
                {expired_count}
            </div>
            <div style="color: #6B7280; font-size: 16px; font-weight: 600;">
                Expired Contracts
            </div>
            <div style="
                background: #F3F4F6;
                padding: 4px 8px;
                border-radius: 6px;
                margin-top: 8px;
                font-size: 12px;
                color: #374151;
            ">
                Urgent compliance review
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div style="
            background: white;
            border-radius: 12px;
            padding: 20px;
            border-top: 4px solid #0B5ED7;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            text-align: center;
        ">
            <div style="color: #64748B; font-size: 14px; font-weight: 600; margin-bottom: 8px;">
                📊 Renewal Burden
            </div>
            <div style="color: #0B1F33; font-size: 32px; font-weight: 800;">
                {renewal_burden:.1f}%
            </div>
            <div style="color: #0B5ED7; font-size: 14px; font-weight: 600;">
                Due for Renewal
            </div>
            <div style="
                background: #EFF6FF;
                padding: 4px 8px;
                border-radius: 6px;
                margin-top: 8px;
                font-size: 12px;
                color: #1E40AF;
            ">
                Contracts requiring attention
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    
    # ============ STRATEGIC VISUALIZATIONS ============
    col1, col2 = st.columns([2, 3])
    
    with col1:
        st.markdown("""
        <div style="
            background: white;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            height: 100%;
        ">
            <h3 style="color: #0B1F33; margin-top: 0; margin-bottom: 16px;">
                📈 Supplier Concentration
            </h3>
        """, unsafe_allow_html=True)
        
        # Supplier concentration analysis
        sup_df = (
            df.groupby("Supplier", as_index=False)
            .agg(Contracts=("ContractID", "count"))
            .sort_values("Contracts", ascending=False)
            .head(5)
        )
        
        if px and not sup_df.empty:
            fig_sup = px.bar(
                sup_df,
                x="Supplier",
                y="Contracts",
                text="Contracts",
                color_discrete_sequence=["#0B5ED7"],
                template="plotly_white"
            )
            fig_sup.update_layout(
                height=300,
                margin=dict(t=20, b=20, l=20, r=20),
                xaxis_title=None,
                yaxis_title="Number of Contracts",
                showlegend=False,
                plot_bgcolor='white',
                paper_bgcolor='white',
            )
            fig_sup.update_traces(
                texttemplate='%{text}',
                textposition='outside',
                marker_line_width=0
            )
            fig_sup.update_xaxes(
                tickfont=dict(size=13, color="#0B1F33")
            )
            fig_sup.update_yaxes(
                tickfont=dict(size=13, color="#0B1F33"),
                title_font=dict(size=14, color="#0B1F33")
            )
            st.plotly_chart(fig_sup, use_container_width=True, config={'displayModeBar': False})
        
        st.markdown("""
        <div style="
            background: #F8FAFC;
            padding: 12px;
            border-radius: 8px;
            margin-top: 16px;
            font-size: 14px;
            color: #475569;
        ">
            <strong>Strategic Insight:</strong> Monitor supplier dependency. 
                    </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style="
            background: white;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
            height: 100%;
        ">
            <h3 style="color: #0B1F33; margin-top: 0; margin-bottom: 16px;">
                ⚠️ Contract Portfolio Health
            </h3>
        """, unsafe_allow_html=True)
        
        # Contract health dashboard
        status_df = df.groupby("Status").size().reset_index(name='Count')
        
        # Create status categories
        status_categories = {
            "ACTIVE": {"name": "✅ Healthy", "color": "#10B981"},
            "DUE_30_DAYS": {"name": "🟡 Monitor", "color": "#F59E0B"},
            "DUE_10_DAYS": {"name": "🔴 Action", "color": "#EF4444"},
            "EXPIRED": {"name": "⚫ Critical", "color": "#6B7280"}
        }
        
        if px and not status_df.empty:
            # Transform data
            status_df['Display'] = status_df['Status'].apply(
                lambda x: status_categories.get(x, {'name': x})['name']
            )
            status_df['Color'] = status_df['Status'].apply(
                lambda x: status_categories.get(x, {'color': '#CBD5E1'})['color']
            )
            
            fig_health = px.pie(
                status_df,
                names="Display",
                values="Count",
                color="Display",
                color_discrete_map={
                    "✅ Healthy": "#10B981",
                    "🟡 Monitor": "#F59E0B",
                    "🔴 Action": "#EF4444",
                    "⚫ Critical": "#6B7280"
                },
                hole=0.5,
                template="plotly_white"
            )
            fig_health.update_layout(
                height=300,
                margin=dict(t=20, b=20, l=20, r=20),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.2,
                    xanchor="center",
                    x=0.5
                ),
                annotations=[dict(
                    text=f"{total_contracts}<br>Total",
                    x=0.5, y=0.5,
                    font_size=16,
                    showarrow=False
                )]
            )
            fig_health.update_traces(
                textinfo='percent+label',
                textposition='outside'
            )
            st.plotly_chart(fig_health, use_container_width=True, config={'displayModeBar': False})
        
        st.markdown("""
        <div style="
            background: #F8FAFC;
            padding: 12px;
            border-radius: 8px;
            margin-top: 16px;
            font-size: 13px;
            color: #475569;
        ">
            <strong>Portfolio Health:</strong> Monitor contract lifecycle status for proactive renewal management.
        </div>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    
    # ============ ACTIONABLE INTELLIGENCE ============
    st.markdown("### 🎯 Actionable Intelligence Center")
    
    # Create tabs for different action levels
    tab1, tab2, tab3, tab4 = st.tabs([
        f"🚨 Immediate Actions ({critical_count})",
        f"📋 Strategic Reviews ({due_60_count})", 
        f"📊 Portfolio Analysis",
        f"📋 All Contracts ({total_contracts})"
    ])
    
    with tab1:
        if critical_count > 0:
            critical_df = df[df["Status"] == "DUE_30_DAYS"].sort_values("DaysLeft")
            
            for _, row in critical_df.iterrows():
                days_color = "#EF4444" if row["DaysLeft"] <= 30 else "#F59E0B"
                
                st.markdown(f"""
                <div style="
                    background: white;
                    border-left: 4px solid {days_color};
                    padding: 16px;
                    margin-bottom: 12px;
                    border-radius: 0 8px 8px 0;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.05);
                    border: 1px solid #E2E8F0;
                ">
                    <div style="display: flex; justify-content: space-between; align-items: start;">
                        <div style="flex: 1;">
                            <div style="color: #0B1F33; font-weight: 600; font-size: 16px;">
                                {row['ContractTitle']}
                            </div>
                            <div style="color: #64748B; font-size: 14px; margin: 4px 0;">
                                Supplier: <strong>{row['Supplier']}</strong> • Manager: {row['ContractManager']}
                            </div>
                        </div>
                        <div style="
                            background: {days_color};
                            color: white;
                            padding: 6px 16px;
                            border-radius: 20px;
                            font-weight: 700;
                            font-size: 14px;
                            min-width: 100px;
                            text-align: center;
                        ">
                            {row['DaysLeft']} DAYS
                        </div>
                    </div>
                    <div style="
                        display: flex;
                        gap: 16px;
                        margin-top: 12px;
                        padding-top: 12px;
                        border-top: 1px solid #E2E8F0;
                    ">
                        <a href="mailto:{row['ContractManagerEmail']}" style="
                            color: #0B5ED7;
                            text-decoration: none;
                            font-size: 13px;
                            font-weight: 600;
                        ">
                            ✉️ Contact Manager
                        </a>
                        <span style="color: #94A3B8; font-size: 13px;">
                            Expires: {row['ContractExpirationDate'].strftime('%d %b %Y')}
                        </span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.success("✅ No critical actions required at this time.")
    
    with tab2:
        if due_60_count > 0:
            due_df = df[df["Status"].isin(["DUE_30_DAYS"])].sort_values("DaysLeft")
            
            # Group by month for strategic planning
            due_df["ExpiryMonth"] = pd.to_datetime(due_df["ContractExpirationDate"]).dt.strftime("%B %Y")
            monthly_summary = due_df.groupby("ExpiryMonth").size()
            
            st.markdown("#### 📅 Monthly Renewal Schedule")
            
            for month, count in monthly_summary.items():
                st.markdown(f"""
                <div style="
                    background: #FFFBEB;
                    padding: 16px;
                    margin-bottom: 12px;
                    border-radius: 8px;
                    border-left: 4px solid #F59E0B;
                    border: 1px solid #FDE68A;
                ">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div style="color: #92400E; font-weight: 600; font-size: 16px;">
                            {month}
                        </div>
                        <div style="
                            background: #F59E0B;
                            color: white;
                            padding: 4px 12px;
                            border-radius: 12px;
                            font-weight: 700;
                            font-size: 14px;
                        ">
                            {count} Contracts
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            st.dataframe(
                due_df[[
                    "ContractTitle", "Supplier", "ContractExpirationDate",
                    "DaysLeft", "ContractManager"
                ]],
                use_container_width=True,
                hide_index=True
            )
    
    with tab3:
        # Strategic metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            supplier_count = df["Supplier"].nunique()
            st.metric("Strategic Suppliers", f"{supplier_count:,}")
        
        with col2:
            manager_count = df["ContractManager"].nunique()
            st.metric("Responsible Managers", f"{manager_count:,}")
        
        with col3:
            avg_days = df[df['Status'] != 'EXPIRED']['DaysLeft'].mean()
            st.metric("Avg Renewal Window", f"{avg_days:.0f} days")
        
        # Top suppliers table
        st.markdown("#### 🏢 Top 5 Framework Contract Holders")
        
        supplier_stats = (
            df.groupby("Supplier")
            .agg(
                Contracts=("ContractID", "count"),
                Avg_Days_Left=("DaysLeft", "mean"),
                Status=("Status", lambda x: x.mode()[0] if not x.empty else "ACTIVE")
            )
            .sort_values("Contracts", ascending=False)
            .head(5)
            .reset_index()
        )
        
        st.dataframe(
            supplier_stats,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Supplier": st.column_config.TextColumn(
                    "Supplier",
                    width="large"
                ),
                "Contracts": st.column_config.NumberColumn(
                    "Contracts",
                    format="%d",
                    width="small"
                ),
                "Avg_Days_Left": st.column_config.NumberColumn(
                    "Avg Days Left",
                    format="%.0f days",
                    width="medium"
                ),
                "Status": st.column_config.TextColumn(
                    "Status",
                    width="small"
                )
            }
        )
    with tab4:
        st.markdown("#### 📋 Complete Framework Contracts Register")
        st.caption("All contracts with real‑time status and key details")
    
    # Prepare dataframe for display
        display_cols = [
        "ContractTitle", "Supplier", "ContractManager", 
        "ContractExpirationDate", "DaysLeft", "Status"
        ]
        display_df = df[display_cols].copy()
        display_df.columns = [
        "Contract Title", "Supplier", "Manager", 
        "Expiration Date", "Days Left", "Status"
        ]
        display_df["Expiration Date"] = pd.to_datetime(display_df["Expiration Date"]).dt.strftime("%d %b %Y")
    
    # Show the table
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # EXPORT BUTTON – only visible in this tab
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Export Full Register (CSV)",
            data=csv,
            file_name="framework_contracts_register.csv",
            mime="text/csv",
            use_container_width=True
        )
    st.divider()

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

