import streamlit as st
import datetime
from utils.tax_calculators import calculate_tax_detailed
from utils.db_manager import save_session, load_session
from utils.theme import apply_global_styles, render_breakdown_table

st.set_page_config(page_title="ITR-4 (Sugam)", layout="wide")
# --- ROUTE PROTECTION ---
if not st.session_state.get("authenticated", False):
    st.switch_page("pages/0_Login.py")
from utils.theme import apply_global_styles, render_breakdown_table, render_header, render_cloud_persistence
apply_global_styles()
render_header()

st.title("👨‍💻 ITR-4 (Sugam): Presumptive Taxation")
st.markdown("For Freelancers, Independent Professionals, and Small Businesses filing under Section 44AD or 44ADA.")

if "bus_type" not in st.session_state:
    st.session_state["bus_type"] = "Profession (44ADA) - 50% Profit"
    st.session_state["turnover_digital"] = 0.0
    st.session_state["turnover_cash"] = 0.0
    st.session_state["presumptive_profit"] = 0.0

tab1, tab2, tab3 = st.tabs(["💼 Business Details", "📈 Other Income", "📊 Tax Computation"])

with tab1:
    st.markdown("### Presumptive Income Declaration")
    
    bus_type = st.radio(
        "Select your Presumptive Taxation Category",
        ["Profession (44ADA) - 50% Profit", "Business (44AD) - 6%/8% Profit"],
        index=0 if "44ADA" in st.session_state["bus_type"] else 1
    )
    st.session_state["bus_type"] = bus_type
    
    col1, col2 = st.columns(2)
    with col1:
        st.session_state["turnover_digital"] = st.number_input(
            "Gross Receipts via Bank / Digital (₹)", 
            value=float(st.session_state.get("turnover_digital", 0.0)),
            help="Receipts via NEFT, RTGS, UPI, Credit Card, etc."
        )
    with col2:
        st.session_state["turnover_cash"] = st.number_input(
            "Gross Receipts in Cash (₹)", 
            value=float(st.session_state.get("turnover_cash", 0.0))
        )
        
    total_receipts = st.session_state["turnover_digital"] + st.session_state["turnover_cash"]
    
    # Calculate Profit
    if "44ADA" in bus_type:
        st.info("💡 **Section 44ADA:** Applies to specified professions (Doctors, Software Devs, Lawyers). Minimum 50% of gross receipts must be declared as profit.")
        if total_receipts > 7500000:
            st.error("🚨 Limit Exceeded! Section 44ADA limit is ₹75 Lakhs. You must undergo a Tax Audit and file ITR-3.")
        st.session_state["presumptive_profit"] = max(total_receipts * 0.50, 0.0)
    else:
        st.info("💡 **Section 44AD:** Applies to eligible businesses. Minimum 6% profit for digital receipts, 8% for cash receipts.")
        if total_receipts > 30000000:
            st.error("🚨 Limit Exceeded! Section 44AD limit is ₹3 Crores. You must undergo a Tax Audit and file ITR-3.")
        profit_digital = st.session_state["turnover_digital"] * 0.06
        profit_cash = st.session_state["turnover_cash"] * 0.08
        st.session_state["presumptive_profit"] = profit_digital + profit_cash
        
    st.markdown(f"""
        <div style="padding: 1rem; border-radius: 8px; background-color: #f0fdf4; border: 1px solid #22c55e;">
            <div style="font-size: 0.85rem; color: #16a34a;">Calculated Presumptive Profit</div>
            <div style="font-size: 1.5rem; font-weight: 700; color: #15803d;">₹{st.session_state['presumptive_profit']:,.0f}</div>
        </div>
    """, unsafe_allow_html=True)

with tab2:
    st.markdown("### Other Taxable Income")
    st.session_state["gross_sal"] = st.number_input("Gross Salary (if any)", value=float(st.session_state.get("gross_sal", 0.0)))
    st.session_state["other_inc_savings"] = st.number_input("Savings Account Interest", value=float(st.session_state.get("other_inc_savings", 0.0)))
    
with tab3:
    st.markdown("### 📊 Advanced Tax Computation Engine")
    
    res_new = calculate_tax_detailed(
        "NEW", False, st.session_state.get("gross_sal", 0.0), 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        st.session_state.get("other_inc_savings", 0.0), 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        presumptive_income=st.session_state["presumptive_profit"]
    )
    
    res_old = calculate_tax_detailed(
        "OLD", False, st.session_state.get("gross_sal", 0.0), 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        st.session_state.get("other_inc_savings", 0.0), 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        presumptive_income=st.session_state["presumptive_profit"]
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
    
    render_breakdown_table({
        "1. Gross Business Receipts": total_receipts,
        "2. Presumptive Profit (Business)": st.session_state["presumptive_profit"],
        "3. Gross Salary": st.session_state.get("gross_sal", 0.0),
        "4. Total Taxable Income (GTI)": res_new["gti"],
        "5. Final Tax Liability": res_new["total_tax"]
    })

# --- SIDEBAR (PERSISTENCE & LOGOUT) ---
session_id = f"USER_{st.session_state.get('user_id')}_ITR4"
with st.sidebar:
    render_cloud_persistence(session_id, "ITR-4")
