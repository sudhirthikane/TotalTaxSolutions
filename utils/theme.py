import streamlit as st

def apply_global_styles():
    st.markdown("""
    <style>
        /* Colorful Gradient Sidebar overriding native Streamlit */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #1e3a8a 0%, #4338ca 100%) !important;
            border-right: none !important;
            box-shadow: 4px 0 15px rgba(0,0,0,0.1) !important;
        }
        
        /* Force Sidebar Text to be stark white for contrast */
        [data-testid="stSidebarNav"] span {
            color: #ffffff !important;
            font-weight: 500 !important;
            letter-spacing: 0.3px;
        }
        
        /* Hover effect for sidebar menu */
        [data-testid="stSidebarNav"] div[data-testid="stSidebarNavItems"] a:hover {
            background-color: rgba(255,255,255,0.15) !important;
            border-radius: 8px;
        }

        /* THIN BORDERS FOR ALL TEXTBOXES & NUMBER INPUTS */
        div[data-baseweb="input"] {
            border: 1px solid #94a3b8 !important; /* Crisp thin slate border */
            border-radius: 6px !important;
            background-color: #ffffff !important;
            transition: all 0.2s ease-in-out !important;
        }
        
        /* Focus state for textboxes */
        div[data-baseweb="input"]:focus-within {
            border: 1px solid #38bdf8 !important; /* Bright cyan border on focus */
            box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.2) !important;
        }
        
        /* Mathematical Breakdown Table Styling */
        .breakdown-table {
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
            margin-top: 15px;
            background: #ffffff;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.03);
            border: 1px solid #e2e8f0;
        }
        .breakdown-table th, .breakdown-table td {
            padding: 14px 20px;
            text-align: left;
            border-bottom: 1px solid #e2e8f0;
            color: #1e293b;
        }
        .breakdown-table th {
            background-color: #f8fafc;
            font-weight: 700;
            color: #64748b;
            text-transform: uppercase;
            font-size: 0.85rem;
            letter-spacing: 0.5px;
        }
        .breakdown-table tr:last-child td {
            border-bottom: none;
            background-color: #f0fdf4; /* Soft success green for final row */
            font-weight: 800;
            color: #166534;
        }
        .amount-col {
            text-align: right !important;
            font-family: 'Courier New', Courier, monospace;
            font-weight: 600;
            font-size: 1.05rem;
        }
        .breakdown-table tr:hover td {
            background-color: #f8fafc;
        }
        .breakdown-table tr:last-child:hover td {
            background-color: #dcfce7;
        }
    </style>
    """, unsafe_allow_html=True)

def render_breakdown_table(data_dict):
    """
    Generates a premium HTML table for the Mathematical Breakdown.
    """
    html = '<table class="breakdown-table">'
    html += '<thead><tr><th>Calculation Component</th><th class="amount-col">Amount (₹)</th></tr></thead>'
    html += '<tbody>'
    for key, value in data_dict.items():
        formatted_val = f"₹{value:,.2f}" if isinstance(value, (int, float)) else value
        html += f'<tr><td>{key}</td><td class="amount-col">{formatted_val}</td></tr>'
    html += '</tbody></table>'
    st.markdown(html, unsafe_allow_html=True)

def render_header():
    """Renders the top-right logout button if the user is authenticated."""
    import streamlit as st
    if st.session_state.get("authenticated", False):
        c1, c2, c3 = st.columns([7, 3, 2])
        with c3:
            st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
            if st.button("🚪 Logout", key="global_logout", type="primary", use_container_width=True):
                st.session_state.clear()
                st.switch_page("pages/0_Login.py")

def render_cloud_persistence(session_id, form_type):
    """Renders the beautiful Cloud Persistence block in the sidebar."""
    import streamlit as st
    from utils.db_manager import save_session, load_session
    
    st.markdown(f"""
        <div style="background: linear-gradient(135deg, #0f172a, #1e293b); padding: 15px; border-radius: 10px; border-left: 5px solid #38bdf8; margin-bottom: 20px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.5);">
            <div style="color: #38bdf8; font-weight: 800; font-size: 1.1rem; margin-bottom: 5px;">💾 Cloud Workspace</div>
            <div style="color: #cbd5e1; font-size: 0.85rem;">Account: <br><span style="color: #ffffff; font-weight: 600;">{st.session_state.get('user_email')}</span></div>
        </div>
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("💾 Save", use_container_width=True, key=f"save_{form_type}"):
            state_dict = {k: v for k, v in st.session_state.items()}
            save_session(session_id, st.session_state.get("pan", "N/A"), form_type, state_dict)
            st.toast("✅ Workspace securely encrypted & saved!")
    with col2:
        if st.button("🔄 Load", use_container_width=True, key=f"load_{form_type}"):
            loaded = load_session(session_id)
            if loaded:
                for k, v in loaded.items():
                    st.session_state[k] = v
                st.rerun()
            else:
                st.toast("⚠️ No saved workspace found.")
