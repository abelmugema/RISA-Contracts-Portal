"""
config.py
RISA Contracts Portal - Page configuration and styling

This module initializes the Streamlit page, applies CSS styling, 
and sets up reusable UI headers.
"""

import streamlit as st

def setup_page():
    """
    Initialize Streamlit page configuration and apply global CSS styling.
    """
    st.set_page_config(
        page_title="RISA Contracts Portal",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.markdown("""
    <style>

    /* Sidebar styling - GOVERNMENT STANDARD */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B1F33 0%, #071426 100%);
        padding-top: 1.2rem;
        border-right: 1px solid rgba(255,255,255,0.08);
    }

    /* Remove default Streamlit spacing */
    section[data-testid="stSidebar"] > div {
        padding-top: 0rem;
    }

    [data-testid="stSidebar"] h1 {
        color: #38BDF8;
        font-size: 22px;
        font-weight: 700;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span {
        color: #E5E7EB;
        font-size: 14px;
    }

    /* Radio buttons styling */
    div[role="radiogroup"] label {
        background: #020617;
        padding: 10px;
        margin-bottom: 6px;
        border-radius: 10px;
        transition: all 0.2s ease-in-out;
    }

    div[role="radiogroup"] label:hover {
        background: #1E293B;
        transform: translateX(4px);
    }

    div[role="radiogroup"] input:checked + div {
        background: #2563EB;
        border-radius: 10px;
        color: white;
    }

    /* Buttons styling */
    .stButton > button {
        width: 100%;
        border-radius: 8px;
        padding: 8px 14px;
        font-size: 15px;
        font-weight: 600;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;                                       
        background: linear-gradient(90deg, #2563EB, #38BDF8);
        ##color: white;  
    }

    </style>
    """, unsafe_allow_html=True)




def show_header():
    """
    Premium government header with Rwanda colors
    """
    st.markdown("""
    <style>
    .premium-header {
        background: linear-gradient(135deg, 
            #0088CE 0%,    /* Rwanda Blue */
            #00A2E8 25%, 
            #0B5ED7 50%, 
            #123B63 100%
        );
        padding: 32px 40px;
        border-radius: 20px;
        margin-bottom: 30px;
        box-shadow: 
            0 25px 50px -12px rgba(0, 0, 0, 0.25),
            0 0 0 1px rgba(255, 255, 255, 0.1);
        position: sticky; 
        top: 0;
        z-index: 100;                
        overflow: hidden;
        border: 1px solid rgba(255, 255, 255, 0.2);
    }
    
    .premium-header::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: 
            radial-gradient(circle at 20% 50%, rgba(255, 255, 255, 0.1) 0%, transparent 50%),
            radial-gradient(circle at 80% 20%, rgba(255, 255, 255, 0.05) 0%, transparent 50%);
    }
    
    .header-title {
        color: #FFFFFF;
        font-size: 36px;
        font-weight: 900;
        letter-spacing: -0.5px;
        margin-bottom: 8px;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
    }
    
    .header-subtitle {
        color: rgba(255, 255, 255, 0.95);
        font-size: 20px;
        font-weight: 500;
        margin-bottom: 12px;
    }
    
    .header-tagline {
        color: rgba(255, 255, 255, 0.8);
        font-size: 14px;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    
    .rwanda-flag {
        display: inline-block;
        width: 20px;
        height: 14px;
        background: linear-gradient(180deg, 
            #00A1DE 0%, 
            #00A1DE 33.33%,
            #FAD201 33.33%,
            #FAD201 66.66%,
            #00853F 66.66%,
            #00853F 100%
        );
        border-radius: 2px;
        vertical-align: middle;
        margin-right: 8px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
    }
    </style>
    
    <div class="premium-header">
        <div class="header-title">Rwanda Framework Contracts Management Portal</div>
        <div class="header-subtitle">National Oversight of Government Procurement & Supplier Governance</div>
        <div class="header-tagline">
            <span class="rwanda-flag"></span>
            Republic of Rwanda • Rwanda Information Society Authority (RISA) 
        </div>
    """, unsafe_allow_html=True)

def init_session_state():
    """
    Initialize session state defaults for the portal.
    """
    if "show_full_register" not in st.session_state:
        st.session_state.show_full_register = False
