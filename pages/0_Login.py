import streamlit as st
import sys
import os
import time

# --- PATH RESOLVER FOR STREAMLIT CLOUD ---
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)
from utils.db_manager import authenticate_user, register_user
from utils.theme import apply_global_styles

st.set_page_config(page_title="Login | TaxMaximizer Pro", layout="centered")
apply_global_styles()

st.markdown("<h1 style='text-align: center; color: #1e3a8a; font-weight: 800; font-family: Inter;'>TaxMaximizer Pro Enterprise</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748b; margin-bottom: 30px;'>Secure Cloud SaaS Portal</p>", unsafe_allow_html=True)

# If already logged in
if st.session_state.get("authenticated", False):
    st.success(f"✅ You are authenticated as **{st.session_state.get('user_email')}**.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Go to Main Dashboard", use_container_width=True):
            st.switch_page("Home.py")
    with col2:
        if st.button("Logout", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state["user_id"] = None
            st.session_state["user_email"] = None
            st.rerun()
    st.stop()

# Auth Tabs
tab1, tab2 = st.tabs(["🔒 Secure Login", "📝 Create Account"])

with tab1:
    st.markdown("### Sign In to Your Account")
    login_email = st.text_input("Email Address", key="login_email")
    login_pass = st.text_input("Password", type="password", key="login_pass")
    
    if st.button("Authenticate", type="primary", use_container_width=True):
        if login_email and login_pass:
            with st.spinner("Verifying credentials..."):
                success, result = authenticate_user(login_email, login_pass)
                if success:
                    st.session_state["authenticated"] = True
                    st.session_state["user_id"] = result # Database ID
                    st.session_state["user_email"] = login_email
                    st.success("✅ Authentication successful! Redirecting to your secure dashboard...")
                    time.sleep(1)
                    st.switch_page("Home.py")
                else:
                    st.error(f"🚨 Authentication Failed: {result}")
        else:
            st.warning("Please enter your email and password.")

with tab2:
    st.markdown("### Register a New Account")
    reg_email = st.text_input("Email Address", key="reg_email")
    reg_pass = st.text_input("Password", type="password", key="reg_pass")
    reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm")
    
    if st.button("Create Account", type="primary", use_container_width=True):
        if reg_email and reg_pass and reg_confirm:
            if reg_pass == reg_confirm:
                with st.spinner("Provisioning secure account..."):
                    success, msg = register_user(reg_email, reg_pass)
                    if success:
                        st.success("✅ Account provisioned successfully! You can now switch to the Login tab.")
                    else:
                        st.error(f"🚨 Registration Failed: {msg}")
            else:
                st.error("🚨 Passwords do not match.")
        else:
            st.warning("Please fill out all registration fields.")
