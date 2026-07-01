import streamlit as st
import datetime
from utils.tax_calculators import calculate_firm_tax
from utils.theme import apply_global_styles, render_breakdown_table

st.set_page_config(page_title="ITR-5 (Firms & LLPs)", layout="wide")
# --- ROUTE PROTECTION ---
if not st.session_state.get("authenticated", False):
    st.switch_page("pages/0_Login.py")
from utils.theme import apply_global_styles, render_breakdown_table, render_header, render_cloud_persistence
apply_global_styles()
render_header()

st.title("🤝 ITR-5: Partnership Firms & LLPs")
st.markdown("For Partnership Firms, LLPs, AOPs, and BOIs subject to Flat 30% Tax and Section 40(b) limits.")

if "firm_gross" not in st.session_state:
    st.session_state["firm_gross"] = 0.0
    st.session_state["firm_exp"] = 0.0
    st.session_state["firm_remun"] = 0.0
    
tab1, tab2, tab3 = st.tabs(["📊 Book Profit Calculation", "👨‍💼 Partner Remuneration", "📈 Tax Computation"])

with tab1:
    st.markdown("### Step 1: Calculate Book Profit")
    
    col1, col2 = st.columns(2)
    with col1:
        st.session_state["firm_gross"] = st.number_input("Gross Receipts / Turnover", value=float(st.session_state["firm_gross"]))
    with col2:
        st.session_state["firm_exp"] = st.number_input("Operating Expenses (excluding Partner Remuneration)", value=float(st.session_state["firm_exp"]))
        
    book_profit = st.session_state["firm_gross"] - st.session_state["firm_exp"]
    st.markdown(f"### Calculated Book Profit: ₹{book_profit:,.0f}")
    
with tab2:
    st.markdown("### Step 2: Section 40(b) Remuneration Claim")
    st.info("The Income Tax Act strictly caps the amount of remuneration (salary, bonus, commission) you can pay to working partners.")
    
    st.session_state["firm_remun"] = st.number_input("Actual Remuneration Paid to Partners", value=float(st.session_state["firm_remun"]))
    
    res = calculate_firm_tax(book_profit, st.session_state["firm_remun"])
    
    st.markdown(f"**Maximum Remuneration Allowed u/s 40(b):** ₹{res['max_remuneration']:,.0f}")
    
    if st.session_state["firm_remun"] > res['max_remuneration']:
        st.error(f"🚨 Disallowance! You paid ₹{st.session_state['firm_remun']:,.0f}, but Section 40(b) only allows ₹{res['max_remuneration']:,.0f}. The excess ₹{st.session_state['firm_remun'] - res['max_remuneration']:,.0f} will be added back to taxable income.")
    else:
        st.success("✅ Remuneration paid is within legal limits.")

with tab3:
    st.markdown("### 📊 Advanced Tax Computation Engine (Firms)")
    
    c3, c4 = st.columns(2)
    with c3:
        st.markdown(f"""
            <div style="padding: 1rem; border-radius: 8px; background-color: #7e22ce; color: white;">
                <div style="font-size: 0.85rem; opacity: 0.9;">Total Tax Liability (Flat 30%)</div>
                <div style="font-size: 1.5rem; font-weight: 700;">₹{res["total_tax"]:,.0f}</div>
            </div>
        """, unsafe_allow_html=True)
        
    st.divider()
    st.markdown("#### Mathematical Breakdown")
    
    render_breakdown_table({
        "1. Book Profit": res["book_profit"],
        "2. Allowed Remuneration u/s 40(b)": res["allowed_remuneration"],
        "3. Net Taxable Income": res["taxable_income"],
        "4. Flat Tax (@30%)": res["base_tax"],
        "5. Surcharge (@12% > 1Cr)": res["surcharge"],
        "6. Health & Education Cess (4%)": res["cess"],
        "7. Final Tax Liability": res["total_tax"]
    })

# --- SIDEBAR (PERSISTENCE & LOGOUT) ---
session_id = f"USER_{st.session_state.get('user_id')}_ITR5"
with st.sidebar:
    render_cloud_persistence(session_id, "ITR-5")
