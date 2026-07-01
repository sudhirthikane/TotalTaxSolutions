import streamlit as st
import datetime
from utils.tax_calculators import calculate_tax_detailed
from utils.db_manager import save_session, load_session
from utils.theme import apply_global_styles, render_breakdown_table

st.set_page_config(page_title="ITR-3 (Business & F&O)", layout="wide")
# --- ROUTE PROTECTION ---
if not st.session_state.get("authenticated", False):
    st.switch_page("pages/0_Login.py")
from utils.theme import apply_global_styles, render_breakdown_table, render_header, render_cloud_persistence
apply_global_styles()
render_header()

st.title("🏢 ITR-3: Business, Profession & F&O")
st.markdown("For Individuals/HUFs with Proprietary Business or Trading Income requiring Books of Accounts.")

# State initialization and User Binding
session_id = f"USER_{st.session_state.get('user_id')}_ITR3"
st.session_state["session_id"] = session_id

def init_fields():
    fields = [
        "fno_profit", "fno_loss", "fno_turnover",
        "gross_receipts", "cogs", "rent", "salaries", "depreciation", "other_exp",
        "net_profit",
        "capital", "loans", "fixed_assets", "current_assets",
        "gross_sal"
    ]
    for f in fields:
        if f not in st.session_state:
            st.session_state[f] = 0.0

init_fields()

with st.sidebar:
    render_cloud_persistence(session_id, "ITR-3")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs(["📉 F&O Trading", "📊 Profit & Loss Account", "⚖️ Balance Sheet", "📈 Tax Summary"])

with tab1:
    st.markdown("### Futures & Options (F&O) / Intraday Trading")
    st.info("F&O Turnover is the absolute sum of positive and negative differences (Profits + Losses).")
    
    c1, c2 = st.columns(2)
    with c1:
        fno_profit = st.number_input("Sum of Profitable Trades (₹)", value=float(st.session_state["fno_profit"]), key="in_fno_profit")
        st.session_state["fno_profit"] = fno_profit
    with c2:
        fno_loss = st.number_input("Sum of Loss-Making Trades (₹) (Enter as Positive Number)", value=float(st.session_state["fno_loss"]), key="in_fno_loss")
        st.session_state["fno_loss"] = fno_loss
        
    fno_turnover = fno_profit + fno_loss
    fno_net = fno_profit - fno_loss
    st.session_state["fno_turnover"] = fno_turnover
    
    st.markdown(f"**Calculated F&O Turnover:** ₹{fno_turnover:,.0f}")
    if fno_turnover > 100000000:
        st.error("🚨 Tax Audit Mandatory! Turnover exceeds ₹10 Crores (Section 44AB).")
    st.markdown(f"**Net F&O Profit/Loss:** ₹{fno_net:,.0f}")

with tab2:
    st.markdown("### Statement of Profit & Loss")
    
    gross_receipts = st.number_input("Gross Receipts / Sales / Operating Revenue", value=float(st.session_state["gross_receipts"]), key="in_gross")
    st.session_state["gross_receipts"] = gross_receipts
    
    st.markdown("#### Expenses")
    c1, c2 = st.columns(2)
    with c1:
        st.session_state["cogs"] = st.number_input("Cost of Goods Sold (Purchases)", value=float(st.session_state["cogs"]))
        st.session_state["rent"] = st.number_input("Rent, Rates & Taxes", value=float(st.session_state["rent"]))
    with c2:
        st.session_state["salaries"] = st.number_input("Employee Salaries & Wages", value=float(st.session_state["salaries"]))
        st.session_state["other_exp"] = st.number_input("Other Administrative Expenses", value=float(st.session_state["other_exp"]))
        
    st.markdown("#### Depreciation (Block of Assets)")
    st.caption("As approved, using a simplified lump-sum depreciation claim instead of a full Block of Assets grid.")
    st.session_state["depreciation"] = st.number_input("Total Depreciation Claimed", value=float(st.session_state["depreciation"]))
    
    total_exp = st.session_state["cogs"] + st.session_state["rent"] + st.session_state["salaries"] + st.session_state["other_exp"] + st.session_state["depreciation"]
    net_profit = gross_receipts - total_exp + fno_net
    st.session_state["net_profit"] = net_profit
    
    st.markdown(f"### Net Business Profit (Transferred to Capital): ₹{net_profit:,.0f}")

with tab3:
    st.markdown("### Balance Sheet")
    st.caption("Total Sources of Funds must strictly equal Total Application of Funds.")
    
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Sources of Funds (Liabilities)")
        st.session_state["capital"] = st.number_input("Partner's / Proprietor's Capital (Opening)", value=float(st.session_state["capital"]))
        st.session_state["loans"] = st.number_input("Secured & Unsecured Loans", value=float(st.session_state["loans"]))
        
        # Adding current year profit to capital
        total_liab = st.session_state["capital"] + net_profit + st.session_state["loans"]
        st.markdown(f"**Total Liabilities (Including Net Profit):** ₹{total_liab:,.0f}")
        
    with c2:
        st.markdown("#### Application of Funds (Assets)")
        st.session_state["fixed_assets"] = st.number_input("Fixed Assets (Net Block)", value=float(st.session_state["fixed_assets"]))
        st.session_state["current_assets"] = st.number_input("Current Assets (Cash, Bank, Debtors)", value=float(st.session_state["current_assets"]))
        total_assets = st.session_state["fixed_assets"] + st.session_state["current_assets"]
        st.markdown(f"**Total Assets:** ₹{total_assets:,.0f}")
        
    if total_assets != total_liab:
        st.error(f"🚨 Balance Sheet Mismatch! Assets (₹{total_assets:,.0f}) do not equal Liabilities (₹{total_liab:,.0f}). Difference: ₹{abs(total_assets - total_liab):,.0f}")
    else:
        if total_assets > 0:
            st.success("✅ Balance Sheet Tally Matched!")

with tab4:
    st.markdown("### Tax Summary")
    st.session_state["gross_sal"] = st.number_input("Gross Salary (if any)", value=float(st.session_state["gross_sal"]))
    
    # Calculate Tax
    # Business losses cannot be set off against Salary income. Floor at 0 for basic logic.
    business_inc_for_tax = max(0.0, net_profit)
    
    res_new = calculate_tax_detailed(
        "NEW", False, st.session_state["gross_sal"], 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        business_income=business_inc_for_tax
    )
    
    res_old = calculate_tax_detailed(
        "OLD", False, st.session_state["gross_sal"], 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        business_income=business_inc_for_tax
    )
    
    c3, c4 = st.columns(2)
    with c3:
        st.markdown(f"""
            <div style="padding: 1rem; border-radius: 8px; background-color: #2563eb; color: white;">
                <div style="font-size: 0.85rem; opacity: 0.9;">Total Tax (New Regime)</div>
                <div style="font-size: 1.5rem; font-weight: 700;">₹{res_new["total_tax"]:,.0f}</div>
            </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown(f"""
            <div style="padding: 1rem; border-radius: 8px; background-color: #f59e0b; color: white;">
                <div style="font-size: 0.85rem; opacity: 0.9;">Total Tax (Old Regime)</div>
                <div style="font-size: 1.5rem; font-weight: 700;">₹{res_old["total_tax"]:,.0f}</div>
            </div>
        """, unsafe_allow_html=True)

    st.divider()
    st.markdown("#### Mathematical Breakdown (New Regime)")
    
    render_breakdown_table({
        "1. Net Business Profit": net_profit,
        "2. Gross Salary": st.session_state["gross_sal"],
        "3. Total Taxable Income (GTI)": res_new["gti"],
        "4. Tax on Normal Slab Income": res_new["tax_before_cess"],
        "5. Health & Education Cess (4%)": res_new["cess"],
        "6. Final Tax Liability": res_new["total_tax"]
    })
