import streamlit as st
import io
import datetime
from utils.ocr_engine import extract_text_from_pdf, parse_broker_pl_statement
from utils.tax_calculators import calculate_tax_detailed
from utils.db_manager import save_session, load_session
from utils.theme import apply_global_styles, render_breakdown_table

st.set_page_config(page_title="ITR-2 (Capital Gains)", layout="wide")
# --- ROUTE PROTECTION ---
if not st.session_state.get("authenticated", False):
    st.switch_page("pages/0_Login.py")
from utils.theme import apply_global_styles, render_breakdown_table, render_header, render_cloud_persistence
apply_global_styles()
render_header()

st.title("📈 ITR-2: Capital Gains & Salary")
st.markdown("For Individuals/HUFs with Stock, Crypto, or Real Estate Capital Gains.")

# State initialization and User Binding
session_id = f"USER_{st.session_state.get('user_id')}_ITR2"

if "stcg" not in st.session_state:
    st.session_state["stcg"] = 0.0
    st.session_state["ltcg"] = 0.0
    st.session_state["gross_sal"] = 0.0

tab1, tab2, tab3 = st.tabs(["📂 Upload Broker P&L", "📊 Capital Gains Summary", "📈 Tax Computation"])

with tab1:
    st.markdown("### Upload Broker Tax P&L Statement")
    st.info("Upload your Tax P&L PDF from Zerodha, Groww, Upstox, etc.")
    uploaded_pl = st.file_uploader("Upload P&L PDF", type="pdf", key="pl_uploader")
    
    if uploaded_pl is not None:
        if st.button("Extract Capital Gains", type="primary"):
            text = extract_text_from_pdf(uploaded_pl)
            parsed = parse_broker_pl_statement(text)
            
            st.session_state["stcg"] = parsed.get("stcg", 0.0)
            st.session_state["ltcg"] = parsed.get("ltcg", 0.0)
            
            if parsed.get("fno", 0.0) != 0.0 or parsed.get("intraday", 0.0) != 0.0:
                st.error("🚨 Business Income Detected! You have F&O or Intraday trades. You MUST file ITR-3, not ITR-2.")
            else:
                st.success("✅ Capital Gains Extracted Successfully! Check the 'Capital Gains Summary' tab.")

with tab2:
    st.markdown("### Schedule CG (Capital Gains)")
    st.caption("Values are auto-filled from your Broker P&L. You can manually override them below.")
    
    col1, col2 = st.columns(2)
    with col1:
        stcg_val = st.number_input("Short-Term Capital Gains (111A) @ 20%", value=float(st.session_state["stcg"]))
        st.session_state["stcg"] = stcg_val
    with col2:
        ltcg_val = st.number_input("Long-Term Capital Gains (112A) @ 12.5%", value=float(st.session_state["ltcg"]))
        st.session_state["ltcg"] = ltcg_val
        
    st.divider()
    st.markdown("### Salary Income (Simplified)")
    gross_val = st.number_input("Gross Salary", value=float(st.session_state["gross_sal"]))
    st.session_state["gross_sal"] = gross_val

with tab3:
    st.markdown("### 📊 Advanced Tax Computation Engine")
    st.caption("Capital gains are taxed at Special Rates and do not benefit from Chapter VI-A deductions.")
    
    res_new = calculate_tax_detailed(
        "NEW", False, st.session_state["gross_sal"], 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        stcg=st.session_state["stcg"], ltcg=st.session_state["ltcg"]
    )
    
    res_old = calculate_tax_detailed(
        "OLD", False, st.session_state["gross_sal"], 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        stcg=st.session_state["stcg"], ltcg=st.session_state["ltcg"]
    )
    
    col3, col4 = st.columns(2)
    with col3:
        st.markdown(f"""
            <div style="padding: 1rem; border-radius: 8px; background-color: #2563eb; color: white;">
                <div style="font-size: 0.85rem; opacity: 0.9;">Total Tax (New Regime)</div>
                <div style="font-size: 1.5rem; font-weight: 700;">₹{res_new["total_tax"]:,.0f}</div>
            </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
            <div style="padding: 1rem; border-radius: 8px; background-color: #f59e0b; color: white;">
                <div style="font-size: 0.85rem; opacity: 0.9;">Total Tax (Old Regime)</div>
                <div style="font-size: 1.5rem; font-weight: 700;">₹{res_old["total_tax"]:,.0f}</div>
            </div>
        """, unsafe_allow_html=True)
        
    st.divider()
    st.markdown("#### Mathematical Breakdown (New Regime)")
    
    stcg_tax = res_new["stcg_tax"] = st.session_state["stcg"] * 0.20
    ltcg_tax = res_new["ltcg_tax"] = max(0.0, st.session_state["ltcg"] - 125000) * 0.125
    
    render_breakdown_table({
        "1. Gross Total Income (GTI)": res_new["gti"],
        "2. Short-Term Gains (STCG)": st.session_state["stcg"],
        "3. Long-Term Gains (LTCG)": st.session_state["ltcg"],
        "4. Tax on STCG (@20%)": stcg_tax,
        "5. Tax on LTCG (@12.5% over 1.25L)": ltcg_tax,
        "6. Tax on Normal Slab Income": res_new["tax_before_cess"] - stcg_tax - ltcg_tax,
        "7. Health & Education Cess (4%)": res_new["cess"],
        "8. Final Tax Liability": res_new["total_tax"]
    })

# --- SIDEBAR (PERSISTENCE & LOGOUT) ---
with st.sidebar:
    render_cloud_persistence(session_id, "ITR-2")
