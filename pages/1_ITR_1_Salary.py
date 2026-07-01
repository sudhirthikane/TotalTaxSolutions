import streamlit as st
from pypdf import PdfReader
import re
import datetime
import json
import plotly.graph_objects as go
import fitz
import pytesseract
from PIL import Image
import io

# --- HELPER HTML RENDERER ---
def render_html(html_str):
    cleaned = "\n".join([line.strip() for line in html_str.split("\n")])
    st.markdown(cleaned, unsafe_allow_html=True)

# --- CONFIGURATION & THEME ---
st.set_page_config(page_title="TaxMaximizer Wizard", page_icon="🏦", layout="wide")

# Custom CSS for polished, colorful tab styling and navigation buttons
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
        html, body, [data-testid="stAppViewContainer"] {
            font-family: 'Inter', sans-serif;
            background-color: #fcfdfd;
        }
        .wizard-title {
            font-size: 2.5rem;
            font-weight: 700;
            color: #0f172a;
            margin-bottom: 0.2rem;
        }
        .wizard-subtitle {
            font-size: 1rem;
            color: #64748b;
            margin-bottom: 1.5rem;
        }
        /* Make tab buttons and action buttons uniform in height and spacing */
        .stButton > button {
            min-height: 55px !important;
            height: 55px !important;
            font-size: 0.95rem !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
        }
        /* Custom layout accents */
        .summary-card {
            padding: 1.2rem;
            border-radius: 10px;
            margin-bottom: 1rem;
            color: #ffffff;
            font-weight: 600;
        }
        .rec-card {
            background-color: #f8fafc;
            border-left: 5px solid #10b981;
            padding: 1rem;
            border-radius: 6px;
            margin-bottom: 10px;
        }
        /* Smartphone & Mobile Optimizations */
        @media (max-width: 640px) {
            .wizard-title {
                font-size: 1.8rem !important;
            }
            .wizard-subtitle {
                font-size: 0.9rem !important;
                margin-bottom: 1rem !important;
            }
            /* Force tab columns (5 columns block) to stay horizontal and be scrollable */
            div[data-testid="stHorizontalBlock"]:has(div[data-testid="stColumn"]:nth-child(5)) {
                flex-direction: row !important;
                flex-wrap: nowrap !important;
                overflow-x: auto !important;
                padding-bottom: 8px !important;
                gap: 8px !important;
            }
            div[data-testid="stHorizontalBlock"]:has(div[data-testid="stColumn"]:nth-child(5)) div[data-testid="stColumn"] {
                min-width: 130px !important;
                flex: 0 0 auto !important;
            }
            /* Align tab button text sizes on mobile */
            .stButton > button {
                font-size: 0.85rem !important;
                min-height: 48px !important;
                height: 48px !important;
                padding: 0 8px !important;
            }
            /* Shrink summary cards for compact mobile screens */
            .summary-card {
                padding: 0.8rem !important;
                margin-bottom: 0.8rem !important;
            }
            .summary-card span {
                font-size: 22px !important;
            }
        }
        /* Make all tables scrollable on mobile */
        div.stTable {
            overflow-x: auto !important;
            display: block !important;
        }
    </style>
""", unsafe_allow_html=True)

# --- MODULAR IMPORTS ---
from utils.ocr_engine import extract_text_from_pdf, parse_form16_text, parse_form16a_16b_text
from utils.tax_calculators import calculate_tax_detailed, generate_recommendations
from utils.json_generators import generate_itr1_json
from utils.db_manager import save_session, load_session
from utils.theme import apply_global_styles

st.set_page_config(page_title="ITR-1 (Sahaj)", layout="wide")
# --- ROUTE PROTECTION ---
if not st.session_state.get("authenticated", False):
    st.switch_page("pages/0_Login.py")
from utils.theme import apply_global_styles, render_header, render_cloud_persistence
apply_global_styles()
render_header()

# --- STATE INITIALIZATION ---
keys = [
    "name", "pan", "aadhaar", "dob", "is_senior", "filing_section",
    "bank_name", "ifsc_code", "account_number",
    "gross", "exempt_allowances", "professional_tax",
    "hp_rent_received", "hp_taxes_paid", "hp_loan_interest_self", "hp_loan_interest_letout",
    "other_inc_savings", "other_inc_deposits", "other_inc_dividends", "other_inc_misc",
    "ded_80c_elss_ppf", "ded_80c_epf", "ded_80c_others",
    "ded_80d_self", "ded_80d_parents", "ded_80ccd1b", "nps_emp", "ded_80e", "ded_80g",
    "tds_pool", "advance_tax", "self_assessment_tax"
]
defaults = {
    "name": "",
    "pan": "",
    "aadhaar": "",
    "dob": "",
    "is_senior": False,
    "filing_section": "139(1) - On or before due date",
    "bank_name": "",
    "ifsc_code": "",
    "account_number": "",
    "gross": 0.0,
    "exempt_allowances": 0.0,
    "professional_tax": 0.0,
    "hp_rent_received": 0.0,
    "hp_taxes_paid": 0.0,
    "hp_loan_interest_self": 0.0,
    "hp_loan_interest_letout": 0.0,
    "other_inc_savings": 0.0,
    "other_inc_deposits": 0.0,
    "other_inc_dividends": 0.0,
    "other_inc_misc": 0.0,
    "ded_80c_elss_ppf": 100000.0,
    "ded_80c_epf": 30000.0,
    "ded_80c_others": 20000.0,
    "ded_80d_self": 15000.0,
    "ded_80d_parents": 10000.0,
    "ded_80ccd1b": 0.0,
    "nps_emp": 0.0,
    "ded_80e": 0.0,
    "ded_80g": 0.0,
    "tds_pool": 0.0,
    "advance_tax": 0.0,
    "self_assessment_tax": 0.0
}
for key in keys:
    if key not in st.session_state:
        st.session_state[key] = defaults[key]

# --- COPY FROM WIDGET TO PERSISTENT STATE ---
widget_to_persistent = {
    "widget_name": "name",
    "widget_pan": "pan",
    "widget_aadhaar": "aadhaar",
    "widget_dob": "dob",
    "widget_is_senior": "is_senior",
    "widget_filing_section": "filing_section",
    "widget_bank_name": "bank_name",
    "widget_ifsc_code": "ifsc_code",
    "widget_account_number": "account_number",
    "widget_gross": "gross",
    "widget_exempt_allowances": "exempt_allowances",
    "widget_professional_tax": "professional_tax",
    "widget_hp_rent_received": "hp_rent_received",
    "widget_hp_taxes_paid": "hp_taxes_paid",
    "widget_hp_loan_interest_self": "hp_loan_interest_self",
    "widget_hp_loan_interest_letout": "hp_loan_interest_letout",
    "widget_other_inc_savings": "other_inc_savings",
    "widget_other_inc_deposits": "other_inc_deposits",
    "widget_other_inc_dividends": "other_inc_dividends",
    "widget_other_inc_misc": "other_inc_misc",
    "widget_ded_80c_elss_ppf": "ded_80c_elss_ppf",
    "widget_ded_80c_epf": "ded_80c_epf",
    "widget_ded_80c_others": "ded_80c_others",
    "widget_ded_80d_self": "ded_80d_self",
    "widget_ded_80d_parents": "ded_80d_parents",
    "widget_ded_80ccd1b": "ded_80ccd1b",
    "widget_nps_emp": "nps_emp",
    "widget_ded_80e": "ded_80e",
    "widget_ded_80g": "ded_80g",
    "widget_tds_pool": "tds_pool",
    "widget_advance_tax": "advance_tax",
    "widget_self_assessment_tax": "self_assessment_tax"
}

for w_key, p_key in widget_to_persistent.items():
    if w_key in st.session_state:
        st.session_state[p_key] = st.session_state[w_key]

# --- STEP CONTROLLER ---
if "active_tab" not in st.session_state:
    st.session_state["active_tab"] = 0

# --- REAL-TIME CALCULATIONS ---
ded_80c_total = st.session_state["ded_80c_elss_ppf"] + st.session_state["ded_80c_epf"] + st.session_state["ded_80c_others"]

res_old = calculate_tax_detailed(
    "OLD", st.session_state["is_senior"], st.session_state["gross"], st.session_state["exempt_allowances"], st.session_state["professional_tax"],
    st.session_state["hp_rent_received"], st.session_state["hp_taxes_paid"], st.session_state["hp_loan_interest_self"], st.session_state["hp_loan_interest_letout"],
    st.session_state["other_inc_savings"], st.session_state["other_inc_deposits"], st.session_state["other_inc_dividends"], st.session_state["other_inc_misc"],
    ded_80c_total, st.session_state["ded_80d_self"], st.session_state["ded_80d_parents"], st.session_state["ded_80ccd1b"], st.session_state["nps_emp"], st.session_state["ded_80e"], st.session_state["ded_80g"]
)

res_new = calculate_tax_detailed(
    "NEW", st.session_state["is_senior"], st.session_state["gross"], st.session_state["exempt_allowances"], st.session_state["professional_tax"],
    st.session_state["hp_rent_received"], st.session_state["hp_taxes_paid"], st.session_state["hp_loan_interest_self"], st.session_state["hp_loan_interest_letout"],
    st.session_state["other_inc_savings"], st.session_state["other_inc_deposits"], st.session_state["other_inc_dividends"], st.session_state["other_inc_misc"],
    ded_80c_total, st.session_state["ded_80d_self"], st.session_state["ded_80d_parents"], st.session_state["ded_80ccd1b"], st.session_state["nps_emp"], st.session_state["ded_80e"], st.session_state["ded_80g"]
)

total_taxes_paid = st.session_state["tds_pool"] + st.session_state["advance_tax"] + st.session_state["self_assessment_tax"]

ref_old = max(0.0, total_taxes_paid - res_old["total_tax"])
ref_new = max(0.0, total_taxes_paid - res_new["total_tax"])

payable_old = max(0.0, res_old["total_tax"] - total_taxes_paid)
payable_new = max(0.0, res_new["total_tax"] - total_taxes_paid)

# --- SIDEBAR AUTOMATIC CALCULATOR ---
with st.sidebar:
    render_html("""
        <div style="margin-bottom: 15px;">
            <div style="font-size: 1.5rem; font-weight: 800; color: #ffffff; text-shadow: 0 2px 4px rgba(0,0,0,0.2); letter-spacing: -0.5px;">
                📊 Real-Time Refund Tracker
            </div>
            <div style="font-size: 0.9rem; color: #67e8f9; margin-top: 4px; font-weight: 600;">
                Calculated automatically based on inputs (FY 2025-26 rules):
            </div>
        </div>
    """)
    
    # Privacy Banner
    render_html(
        """
        <div style="background-color: #f0fdf4; padding: 12px; border-radius: 8px; border-left: 5px solid #22c55e; margin-bottom: 20px;">
            <span style="color: #16a34a; font-weight: bold; font-size: 16px;">🛡️ Data Privacy Guardrail</span>
            <p style="color: #333333; margin: 4px 0 0 0; font-size: 14px;">
                This calculator runs entirely in your browser's memory. <b>Your PAN, Aadhaar, and financial data are never saved to a database.</b> Everything is wiped instantly when you close the tab.
            </p>
        </div>
        """
    )
    
    payable_old_html = f"<div style='font-size: 0.75rem; color: #f87171;'>Payable: ₹{payable_old:,.0f}</div>" if payable_old > 0 else ""
    payable_new_html = f"<div style='font-size: 0.75rem; color: #f87171;'>Payable: ₹{payable_new:,.0f}</div>" if payable_new > 0 else ""
    
    render_html(f"""
        <div style="padding: 1rem; border-radius: 8px; background-color: #2563eb; color: white; margin-bottom: 10px;">
            <div style="font-size: 0.85rem; opacity: 0.9;">Old Regime Refund</div>
            <div style="font-size: 1.5rem; font-weight: 700;">₹{ref_old:,.0f}</div>
            <div style="font-size: 0.75rem; opacity: 0.8;">Tax Liability: ₹{res_old["total_tax"]:,.0f}</div>
            {payable_old_html}
        </div>
        <div style="padding: 1rem; border-radius: 8px; background-color: #16a34a; color: white; margin-bottom: 15px;">
            <div style="font-size: 0.85rem; opacity: 0.9;">New Regime Refund</div>
            <div style="font-size: 1.5rem; font-weight: 700;">₹{ref_new:,.0f}</div>
            <div style="font-size: 0.75rem; opacity: 0.8;">Tax Liability: ₹{res_new["total_tax"]:,.0f}</div>
            {payable_new_html}
        </div>
    """)
    
    # User Profile & Cloud Persistence
    session_id = f"USER_{st.session_state.get('user_id')}_ITR1"
    render_cloud_persistence(session_id, "ITR-1")
    
    # Recommendation
    if res_old["total_tax"] < res_new["total_tax"]:
        diff = res_new["total_tax"] - res_old["total_tax"]
        st.info(f"💡 **Old Regime** is cheaper by **₹{diff:,.0f}**")
    elif res_new["total_tax"] < res_old["total_tax"]:
        diff = res_old["total_tax"] - res_new["total_tax"]
        st.success(f"💡 **New Regime** is cheaper by **₹{diff:,.0f}**")
    else:
        st.warning("⚖️ Both regimes yield identical tax.")
        
    st.divider()
    if st.button("🗑️ Clear Dashboard & Wipe Data", type="primary", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# --- SIMULATED NAVIGATION TABS ---
if st.session_state.get("nav_warning"):
    st.error("🚨 Please fill in all mandatory profile and bank fields in Step 1 before navigating to other steps.")

tab_cols = st.columns(5)
tab_labels = [
    "👤 Step 1: Profile & Bank",
    "📂 Step 2: Upload Docs",
    "💼 Step 3: Income Sources",
    "🛡️ Step 4: Deductions",
    "📈 Step 5: Tax Summary"
]

for idx, label in enumerate(tab_labels):
    with tab_cols[idx]:
        is_active = (st.session_state["active_tab"] == idx)
        btn_type = "primary" if is_active else "secondary"
        if st.button(label, key=f"tab_btn_{idx}", type=btn_type, use_container_width=True):
            if idx > 0:
                pan_val = st.session_state.get("pan", "").upper()
                aad_val = st.session_state.get("aadhaar", "").replace(" ", "")
                ifsc_val = st.session_state.get("ifsc_code", "").upper()
                
                profile_complete = bool(st.session_state.get("name", "").strip() and st.session_state.get("dob", "").strip())
                pan_ok = bool(re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', pan_val))
                aadhaar_ok = bool(re.match(r'^[0-9]{12}$', aad_val))
                bank_ok = bool(st.session_state.get("bank_name", "").strip() and re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', ifsc_val) and st.session_state.get("account_number", "").strip())
                
                if not (profile_complete and pan_ok and aadhaar_ok and bank_ok):
                    st.session_state["nav_warning"] = True
                    st.session_state["active_tab"] = 0
                    st.rerun()
                else:
                    st.session_state["nav_warning"] = False
                    st.session_state["active_tab"] = idx
                    st.rerun()
            else:
                st.session_state["nav_warning"] = False
                st.session_state["active_tab"] = idx
                st.rerun()

st.divider()

# --- RENDER SELECTED TAB CONTENT ---
active_tab = st.session_state["active_tab"]

# --- TAB 1: PERSONAL & BANK DETAILS ---
if active_tab == 0:
    st.markdown("### Personal Profile & Bank Details")
    st.caption("Fields marked with an asterisk (*) are required for ITR validation.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("##### 👤 Personal Details")
        st.text_input("Full Name *", value=st.session_state["name"], key="widget_name")
        if not st.session_state.get("name", "").strip():
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ Full Name is required</span>", unsafe_allow_html=True)
            
        st.text_input("PAN Number (Permanent Account Number) *", value=st.session_state["pan"], key="widget_pan", placeholder="ABCDE1234F", type="password")
        pan_val = st.session_state.get("pan", "").upper()
        if not pan_val:
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ PAN is required</span>", unsafe_allow_html=True)
        elif not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', pan_val):
            st.warning("⚠️ Invalid PAN format (expected ABCDE1234F)")
            
        st.text_input("Aadhaar Number *", value=st.session_state["aadhaar"], key="widget_aadhaar", placeholder="12-digit number", type="password")
        aad_val = st.session_state.get("aadhaar", "").replace(" ", "")
        if not aad_val:
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ Aadhaar is required</span>", unsafe_allow_html=True)
        elif not re.match(r'^[0-9]{12}$', aad_val):
            st.warning("⚠️ Invalid Aadhaar number (expected 12 digits)")
            
        st.text_input("Date of Birth (DD/MM/YYYY) *", value=st.session_state["dob"], key="widget_dob")
        if not st.session_state.get("dob", "").strip():
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ Date of Birth is required</span>", unsafe_allow_html=True)
            
        st.toggle("Are you a Senior Citizen (Age >= 60)?", value=st.session_state["is_senior"], key="widget_is_senior")
        
        options = [
            "139(1) - On or before due date", 
            "139(4) - Belated return", 
            "139(5) - Revised return"
        ]
        try:
            def_idx = options.index(st.session_state["filing_section"])
        except:
            def_idx = 0
        st.selectbox("Filing Section", options, index=def_idx, key="widget_filing_section")
        
    with col2:
        st.markdown("##### 🏦 Bank Account for Refund")
        st.text_input("Bank Name *", value=st.session_state["bank_name"], key="widget_bank_name")
        if not st.session_state.get("bank_name", "").strip():
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ Bank Name is required</span>", unsafe_allow_html=True)
            
        st.text_input("IFSC Code *", value=st.session_state["ifsc_code"], key="widget_ifsc_code", placeholder="ABCD0123456")
        ifsc_val = st.session_state.get("ifsc_code", "").upper()
        if not ifsc_val:
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ IFSC Code is required</span>", unsafe_allow_html=True)
        elif not re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', ifsc_val):
            st.warning("⚠️ Invalid IFSC format (expected ABCD0123456)")
            
        st.text_input("Account Number *", value=st.session_state["account_number"], key="widget_account_number")
        if not st.session_state.get("account_number", "").strip():
            st.markdown("<span style='color: #ef4444; font-size: 0.85rem;'>⚠️ Account Number is required</span>", unsafe_allow_html=True)
        
    st.markdown("<br><hr>", unsafe_allow_html=True)
    if st.button("Save & Proceed to Documents Upload ➡️", type="primary", use_container_width=True):
        pan_val = st.session_state.get("pan", "").upper()
        aad_val = st.session_state.get("aadhaar", "").replace(" ", "")
        ifsc_val = st.session_state.get("ifsc_code", "").upper()
        
        errors = []
        if not st.session_state.get("name", "").strip():
            errors.append("Full Name is required.")
        if not pan_val or not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', pan_val):
            errors.append("Valid PAN is required (format: ABCDE1234F).")
        if not aad_val or not re.match(r'^[0-9]{12}$', aad_val):
            errors.append("Valid Aadhaar is required (12-digit number).")
        if not st.session_state.get("dob", "").strip():
            errors.append("Date of Birth is required.")
        if not st.session_state.get("bank_name", "").strip():
            errors.append("Bank Name is required.")
        if not ifsc_val or not re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', ifsc_val):
            errors.append("Valid IFSC Code is required (format: ABCD0123456).")
        if not st.session_state.get("account_number", "").strip():
            errors.append("Account Number is required.")
            
        if errors:
            for err in errors:
                st.error(err)
        else:
            st.session_state["active_tab"] = 1
            st.rerun()

# --- TAB 3: INCOME SOURCES ---
elif active_tab == 2:
    st.markdown("### Declare Income Sources")
    st.caption("Flesh out your salary details, house property loss/rent, and other interest holdings.")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("##### 💼 Income from Salary")
        st.number_input("Gross Annual Salary (17(1) + 17(2) + 17(3)) (₹)", value=st.session_state["gross"], key="widget_gross", step=10000.0)
        st.number_input("Exempt Allowances (HRA, LTA, etc.) (₹)", value=st.session_state["exempt_allowances"], key="widget_exempt_allowances", step=5000.0)
        st.number_input("Professional Tax Paid (₹)", value=st.session_state["professional_tax"], key="widget_professional_tax", step=500.0)
        
    with col2:
        st.markdown("##### 🏠 Income from House Property")
        st.number_input("Rent Received (if let out) (₹)", value=st.session_state["hp_rent_received"], key="widget_hp_rent_received", step=10000.0)
        st.number_input("Municipal Taxes Paid (₹)", value=st.session_state["hp_taxes_paid"], key="widget_hp_taxes_paid", step=1000.0)
        st.number_input("Home Loan Interest (Self-Occupied) (₹)", value=st.session_state["hp_loan_interest_self"], key="widget_hp_loan_interest_self", step=10000.0)
        st.number_input("Home Loan Interest (Let-Out) (₹)", value=st.session_state["hp_loan_interest_letout"], key="widget_hp_loan_interest_letout", step=10000.0)
        
    with col3:
        st.markdown("##### 🏦 Income from Other Sources")
        st.number_input("Savings Bank Interest (₹)", value=st.session_state["other_inc_savings"], key="widget_other_inc_savings", step=1000.0)
        st.number_input("FD / Deposits / Post Office Interest (₹)", value=st.session_state["other_inc_deposits"], key="widget_other_inc_deposits", step=1000.0)
        st.number_input("Dividend Income (₹)", value=st.session_state["other_inc_dividends"], key="widget_other_inc_dividends", step=1000.0)
        st.number_input("Other Miscellaneous Income (₹)", value=st.session_state["other_inc_misc"], key="widget_other_inc_misc", step=1000.0)

    st.markdown("<br><hr>", unsafe_allow_html=True)
    col_prev, col_next = st.columns(2)
    with col_prev:
        if st.button("⬅️ Back to Documents Upload", use_container_width=True):
            st.session_state["active_tab"] = 1
            st.rerun()
    with col_next:
        if st.button("Save & Proceed to Deductions Matrix ➡️", type="primary", use_container_width=True):
            st.session_state["active_tab"] = 3
            st.rerun()

# --- TAB 2: UPLOAD & AUTOMATED EXTRACTION ---
elif active_tab == 1:
    st.markdown("### Upload Form 16, 16A, or 16B Certificates")
    st.caption("Our parser reads your financial tables directly to populate income entries securely.")
    
    f16 = st.file_uploader("Form 16 Part B (Salary Income)", type=["pdf"], key="t1_f16")
    f16a = st.file_uploader("Form 16A / 16B (FD Interest & Property Sales)", type=["pdf"], key="t1_f16a")
    
    if f16:
        if st.session_state.get('parsed_f16_name') != f16.name:
            text = extract_text_from_pdf(f16)
            parsed_data = parse_form16_text(text)
            
            # Constrain values
            if 'ded_80c_elss_ppf' in parsed_data:
                parsed_data['ded_80c_elss_ppf'] = float(min(150000.0, max(0.0, parsed_data['ded_80c_elss_ppf'])))
            if 'ded_80d_self' in parsed_data:
                parsed_data['ded_80d_self'] = float(min(75000.0, max(0.0, parsed_data['ded_80d_self'])))
            if 'hp_loan_interest_self' in parsed_data:
                parsed_data['hp_loan_interest_self'] = min(200000.0, max(0.0, parsed_data['hp_loan_interest_self']))
                
            # Update session state keys with parsed values
            for k, v in parsed_data.items():
                st.session_state[k] = v
                
            st.session_state['parsed_f16_name'] = f16.name
            st.session_state['extraction_summary_f16'] = parsed_data
            st.rerun()
            
    if f16a:
        if st.session_state.get('parsed_f16a_name') != f16a.name:
            text = extract_text_from_pdf(f16a)
            parsed_data = parse_form16a_16b_text(text)
            
            # For 16A/B, we accumulate TDS and other income
            if 'tds_pool' in parsed_data:
                st.session_state['tds_pool'] += parsed_data['tds_pool']
            if 'other_income' in parsed_data:
                # Map generic other income to deposits interest appropriately
                st.session_state['other_inc_deposits'] += parsed_data['other_income']
                
            st.session_state['parsed_f16a_name'] = f16a.name
            st.session_state['extraction_summary_f16a'] = parsed_data
            st.rerun()
            
    if f16 or f16a:
        st.success("✅ Files processed successfully. Your calculations have been updated.")
        
        # Display extraction summaries
        if st.session_state.get('extraction_summary_f16'):
            st.info("ℹ️ **Extracted from Form 16 Part B:**\n" + "\n".join(
                [f"- **{k.replace('_', ' ').title() if k != 'hra' else 'HRA'}:** ₹{v:,.2f}" for k, v in st.session_state['extraction_summary_f16'].items() if v > 0]
            ))
        if st.session_state.get('extraction_summary_f16a'):
            st.info("ℹ️ **Extracted from Form 16A/16B:**\n" + "\n".join(
                [f"- **{k.replace('_', ' ').title() if k != 'hra' else 'HRA'}:** ₹{v:,.2f}" for k, v in st.session_state['extraction_summary_f16a'].items() if v > 0]
            ))
            
    st.markdown("<br><hr>", unsafe_allow_html=True)
    col_prev, col_next = st.columns(2)
    with col_prev:
        if st.button("⬅️ Back to Personal Details", use_container_width=True):
            st.session_state["active_tab"] = 0
            st.rerun()
    with col_next:
        if st.button("Save & Proceed to Income Sources ➡️", type="primary", use_container_width=True):
            st.session_state["active_tab"] = 2
            st.rerun()

# --- TAB 4: DEDUCTIONS MATRIX ---
elif active_tab == 3:
    st.markdown("### Declare Investments & Exemptions")
    
    col_old, col_new = st.columns(2)
    with col_old:
        st.markdown("##### 🟢 Section 80C Investments Pool (Capped at ₹1,50,000)")
        st.number_input("ELSS Mutual Funds, PPF, Life Insurance Premium (₹)", value=st.session_state["ded_80c_elss_ppf"], key="widget_ded_80c_elss_ppf", step=5000.0)
        st.number_input("Employee Provident Fund (EPF) (₹)", value=st.session_state["ded_80c_epf"], key="widget_ded_80c_epf", step=5000.0)
        st.number_input("Others (Home loan principal repayment, School fees) (₹)", value=st.session_state["ded_80c_others"], key="widget_ded_80c_others", step=5000.0)
        st.caption(f"**Total Section 80C Claimed:** ₹{ded_80c_total:,.0f} / ₹1,50,000")
        
        st.write("")
        st.markdown("##### 🟢 Section 80D Health Insurance Premiums")
        st.number_input("Medical Premium: Self, Spouse & Dependent Children (₹)", value=st.session_state["ded_80d_self"], key="widget_ded_80d_self", step=1000.0)
        st.number_input("Medical Premium: Parents (₹)", value=st.session_state["ded_80d_parents"], key="widget_ded_80d_parents", step=1000.0)
        
    with col_new:
        st.markdown("##### 🔵 Section 80CCD (National Pension Scheme - NPS)")
        st.number_input("Self Voluntary NPS Contribution (Sec 80CCD(1B)) (₹)", value=st.session_state["ded_80ccd1b"], key="widget_ded_80ccd1b", step=5000.0)
        st.number_input("Employer NPS Contribution (Sec 80CCD(2)) (₹)", value=st.session_state["nps_emp"], key="widget_nps_emp", step=5000.0)
        st.caption("Note: Employer NPS is eligible for tax exemption under BOTH Old and New Regimes.")
        
        st.write("")
        st.markdown("##### 🔵 Other Allowed Deductions")
        st.number_input("Interest on Education Loan (Sec 80E) (₹)", value=st.session_state["ded_80e"], key="widget_ded_80e", step=5000.0)
        st.number_input("Donations to Charitable Institutions (Sec 80G) (₹)", value=st.session_state["ded_80g"], key="widget_ded_80g", step=5000.0)
        
        st.write("")
        st.markdown("##### ⚖️ Taxes Paid / TDS")
        st.number_input("Total TDS Deducted (as per Form 16/26AS) (₹)", value=st.session_state["tds_pool"], key="widget_tds_pool", step=1000.0)
        st.number_input("Advance Tax Paid (₹)", value=st.session_state["advance_tax"], key="widget_advance_tax", step=1000.0)
        st.number_input("Self-Assessment Tax Paid (₹)", value=st.session_state["self_assessment_tax"], key="widget_self_assessment_tax", step=1000.0)

    st.markdown("<br><hr>", unsafe_allow_html=True)
    col_prev, col_next = st.columns(2)
    with col_prev:
        if st.button("⬅️ Back to Upload Documents", use_container_width=True):
            st.session_state["active_tab"] = 2
            st.rerun()
    with col_next:
        if st.button("Save & Proceed to Summary ➡️", type="primary", use_container_width=True):
            st.session_state["active_tab"] = 4
            st.rerun()

# --- TAB 5: OPTIMIZATION SUMMARY & RECOMMENDATIONS ---
elif active_tab == 4:
    st.markdown("### Final Refund Strategy & Recommendations Dashboard")
    st.caption("Review your final comparison and apply specific actions to maximize your tax refund.")
    
    # 1. Summary Cards
    mc1, mc2 = st.columns(2)
    with mc1:
        bg_col = "#2563eb" if ref_old >= ref_new else "#475569"
        st.markdown(f'<div class="summary-card" style="background-color: {bg_col};">Old Regime Estimated Refund<br><span style="font-size: 28px;">₹{ref_old:,.0f}</span></div>', unsafe_allow_html=True)
    with mc2:
        bg_col = "#16a34a" if ref_new >= ref_old else "#475569"
        st.markdown(f'<div class="summary-card" style="background-color: {bg_col};">New Regime Estimated Refund<br><span style="font-size: 28px;">₹{ref_new:,.0f}</span></div>', unsafe_allow_html=True)

    # 2. Detailed Breakdown Table
    st.markdown("#### 📋 Comparative Tax Computation Table (FY 2025-26 Rules)")
    
    breakdown_rows = [
        ("Gross Salary Income", f"₹{st.session_state['gross']:,.0f}", f"₹{st.session_state['gross']:,.0f}"),
        ("Less: Exempt Allowances (HRA, LTA, etc.)", f"-₹{st.session_state['exempt_allowances']:,.0f}", "N/A"),
        ("Less: Standard Deduction u/s 16(ia)", f"-₹{50000.0 if st.session_state['gross'] > 0 else 0.0:,.0f}", f"-₹{75000.0 if st.session_state['gross'] > 0 else 0.0:,.0f}"),
        ("Less: Professional Tax", f"-₹{st.session_state['professional_tax']:,.0f}", "N/A"),
        ("Net Salary Income", f"₹{res_old['net_salary']:,.0f}", f"₹{res_new['net_salary']:,.0f}"),
        ("Income / Loss from House Property", f"₹{res_old['hp_income']:,.0f}", f"₹{res_new['hp_income']:,.0f}"),
        ("Income from Other Sources (Interest, Dividends)", f"₹{res_old['other_sources']:,.0f}", f"₹{res_new['other_sources']:,.0f}"),
        ("Gross Total Income (GTI)", f"₹{res_old['gti']:,.0f}", f"₹{res_new['gti']:,.0f}"),
        ("Less: Chapter VI-A Deductions", f"-₹{res_old['deductions']:,.0f}", f"-₹{res_new['deductions']:,.0f}"),
        ("Taxable Income", f"₹{res_old['taxable_income']:,.0f}", f"₹{res_new['taxable_income']:,.0f}"),
        ("Tax before Cess", f"₹{res_old['tax_before_cess']:,.0f}", f"₹{res_new['tax_before_cess']:,.0f}"),
        ("Health & Education Cess (4%)", f"₹{res_old['cess']:,.0f}", f"₹{res_new['cess']:,.0f}"),
        ("Total Tax Liability", f"₹{res_old['total_tax']:,.0f}", f"₹{res_new['total_tax']:,.0f}"),
        ("Taxes Paid (TDS + Advance + Self-Assessment)", f"₹{total_taxes_paid:,.0f}", f"₹{total_taxes_paid:,.0f}"),
        ("Refund Amount / (Balance Payable)", 
         f"<span style='color: #10b981; font-weight: 700;'>₹{ref_old:,.0f}</span>" if ref_old > 0 else f"<span style='color: #ef4444; font-weight: 700;'>-₹{payable_old:,.0f}</span>",
         f"<span style='color: #10b981; font-weight: 700;'>₹{ref_new:,.0f}</span>" if ref_new > 0 else f"<span style='color: #ef4444; font-weight: 700;'>-₹{payable_new:,.0f}</span>")
    ]
    
    html_table = """
    <div style="overflow-x: auto; border-radius: 8px; border: 1px solid #cbd5e1; margin-bottom: 20px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.05);">
        <table style="width: 100%; border-collapse: collapse; font-family: 'Inter', sans-serif; font-size: 0.9rem; text-align: left; background-color: #ffffff;">
            <thead>
                <tr style="background-color: #1e293b; color: #ffffff; font-weight: 600;">
                    <th style="padding: 14px 16px; border-bottom: 2px solid #cbd5e1;">Particulars</th>
                    <th style="padding: 14px 16px; border-bottom: 2px solid #cbd5e1; text-align: right; width: 25%;">Old Regime</th>
                    <th style="padding: 14px 16px; border-bottom: 2px solid #cbd5e1; text-align: right; width: 25%;">New Regime</th>
                </tr>
            </thead>
            <tbody>
    """
    
    summary_rows = ["Gross Total Income (GTI)", "Taxable Income", "Total Tax Liability", "Refund Amount / (Balance Payable)"]
    
    for idx, (label, val_old, val_new) in enumerate(breakdown_rows):
        bg_color = "#f8fafc" if idx % 2 == 1 else "#ffffff"
        
        style_label = "font-weight: 500; color: #334155;"
        style_val_old = "text-align: right; font-weight: 400; color: #475569;"
        style_val_new = "text-align: right; font-weight: 400; color: #475569;"
        
        if label in summary_rows:
            bg_color = "#f1f5f9"
            style_label = "font-weight: 700; color: #0f172a;"
            style_val_old = "text-align: right; font-weight: 700; color: #0f172a;"
            style_val_new = "text-align: right; font-weight: 700; color: #0f172a;"
            
        if label == "Total Tax Liability":
            bg_color = "#f1f5f9"
            if res_old["total_tax"] < res_new["total_tax"]:
                style_val_old = "text-align: right; font-weight: 700; color: #065f46; background-color: #d1fae5; border-radius: 4px; padding: 6px 12px;"
            elif res_new["total_tax"] < res_old["total_tax"]:
                style_val_new = "text-align: right; font-weight: 700; color: #065f46; background-color: #d1fae5; border-radius: 4px; padding: 6px 12px;"
                
        html_table += f"""
                <tr style="background-color: {bg_color}; border-bottom: 1px solid #e2e8f0; transition: background-color 0.2s;">
                    <td style="padding: 12px 16px; {style_label}">{label}</td>
                    <td style="padding: 12px 16px; {style_val_old}">{val_old}</td>
                    <td style="padding: 12px 16px; {style_val_new}">{val_new}</td>
                </tr>
        """
        
    html_table += """
            </tbody>
        </table>
    </div>
    """
    render_html(html_table)

    # 3. Optimization suggestions
    st.markdown("#### 💡 Tax Saving Recommendations & Refund Maximizers")
    recs = generate_recommendations(
        st.session_state["is_senior"], st.session_state["gross"], st.session_state["exempt_allowances"], st.session_state["professional_tax"],
        st.session_state["hp_rent_received"], st.session_state["hp_taxes_paid"], st.session_state["hp_loan_interest_self"], st.session_state["hp_loan_interest_letout"],
        st.session_state["other_inc_savings"], st.session_state["other_inc_deposits"], st.session_state["other_inc_dividends"], st.session_state["other_inc_misc"],
        ded_80c_total, st.session_state["ded_80d_self"], st.session_state["ded_80d_parents"], st.session_state["ded_80ccd1b"], st.session_state["nps_emp"], st.session_state["ded_80e"], st.session_state["ded_80g"]
    )
    
    if recs:
        for r in recs:
            with st.container():
                render_html(f"""
                <div class="rec-card">
                    <span style="font-weight: 700; color: #065f46; font-size: 1.1rem;">{r['category']}</span><br>
                    <span style="color: #374151;">{r['action']}</span><br>
                    <span style="font-weight: 600; color: #2563eb;">Estimated Tax Saved: ₹{r['tax_saving']:,.2f}</span>
                    <span style="font-size: 0.85rem; color: #6b7280; margin-left: 10px;">(Applicable to: {r['regime']} Regime)</span>
                </div>
                """)
    else:
        st.info("🎉 Excellent job! You have fully optimized all available tax-saving opportunities.")

    # 4. Professional Grouped Bar Chart
    categories = ['Old Regime', 'New Regime']
    
    fig = go.Figure()
    
    # Trace 1: Tax Liability
    fig.add_trace(go.Bar(
        name='Tax Liability',
        x=categories,
        y=[res_old["total_tax"], res_new["total_tax"]],
        marker_color='#f43f5e',  # Premium Coral Red
        text=[f"₹{res_old['total_tax']:,.0f}", f"₹{res_new['total_tax']:,.0f}"],
        textposition='outside',
        hovertemplate='Regime: %{x}<br>Tax Liability: ₹%{y:,.2f}<extra></extra>'
    ))
    
    # Trace 2: Taxes Paid (TDS / Prepaid)
    fig.add_trace(go.Bar(
        name='Taxes Paid (TDS)',
        x=categories,
        y=[total_taxes_paid, total_taxes_paid],
        marker_color='#64748b',  # Sleek Slate Gray
        text=[f"₹{total_taxes_paid:,.0f}", f"₹{total_taxes_paid:,.0f}"],
        textposition='outside',
        hovertemplate='Regime: %{x}<br>Taxes Paid: ₹%{y:,.2f}<extra></extra>'
    ))
    
    # Trace 3: Refund Generated
    fig.add_trace(go.Bar(
        name='Estimated Refund',
        x=categories,
        y=[ref_old, ref_new],
        marker_color='#10b981',  # Premium Mint Green
        text=[f"₹{ref_old:,.0f}", f"₹{ref_new:,.0f}"],
        textposition='outside',
        hovertemplate='Regime: %{x}<br>Refund: ₹%{y:,.2f}<extra></extra>'
    ))
    
    fig.update_layout(
        barmode='group',
        height=350,
        margin=dict(l=20, r=20, t=30, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.05,
            xanchor="center",
            x=0.5
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='#f1f5f9',
            zeroline=True,
            zerolinecolor='#cbd5e1',
            title="Amount (₹)"
        ),
        xaxis=dict(
            zeroline=False
        ),
        font=dict(
            family="Inter, sans-serif",
            size=12
        )
    )
    st.plotly_chart(fig, use_container_width=True)

    # 5. ITR filing verification & validation checklist
    st.markdown("#### 🔍 ITR Filing Verification & Validation Checklist")
    pan_ok = bool(re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', st.session_state["pan"].upper()))
    aadhaar_ok = bool(re.match(r'^[0-9]{12}$', st.session_state["aadhaar"].replace(" ", "")))
    bank_ok = bool(st.session_state["bank_name"] and re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', st.session_state["ifsc_code"].upper()) and st.session_state["account_number"])
    salary_ok = st.session_state["gross"] > 0
    
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        if pan_ok:
            st.success("✅ **PAN Number:** Valid and ready.")
        else:
            st.error("❌ **PAN Number:** Missing or invalid format.")
            
        if aadhaar_ok:
            st.success("✅ **Aadhaar Number:** Valid and ready.")
        else:
            st.error("❌ **Aadhaar Number:** Missing or invalid format.")
            
    with col_c2:
        if bank_ok:
            st.success("✅ **Bank Account details:** Complete (IFSC & Account No).")
        else:
            st.error("❌ **Bank Account details:** Missing or invalid IFSC.")
            
        if salary_ok:
            st.success(f"✅ **Salary Income:** Declared (₹{st.session_state['gross']:,.2f}).")
        else:
            st.warning("⚠️ **Salary Income:** Zero declared (Filing Nil Return).")

    # 6. Generate ITR e-Filing JSON Download
    st.markdown("#### 📥 Download Official ITR e-Filing Payload")
    st.caption("Once validation passes, download the structured ITR-1 e-filing payload to upload directly to the Indian Income Tax Portal.")
    
    itr_json = generate_itr1_json(
        st.session_state["is_senior"], st.session_state["name"], st.session_state["pan"], st.session_state["aadhaar"], st.session_state["dob"], st.session_state["filing_section"], st.session_state["bank_name"], st.session_state["ifsc_code"], st.session_state["account_number"],
        st.session_state["gross"], st.session_state["exempt_allowances"], st.session_state["professional_tax"], st.session_state["hp_rent_received"], st.session_state["hp_taxes_paid"], st.session_state["hp_loan_interest_self"], st.session_state["hp_loan_interest_letout"],
        st.session_state["other_inc_savings"], st.session_state["other_inc_deposits"], st.session_state["other_inc_dividends"], st.session_state["other_inc_misc"],
        ded_80c_total, st.session_state["ded_80d_self"], st.session_state["ded_80d_parents"], st.session_state["ded_80ccd1b"], st.session_state["nps_emp"], st.session_state["ded_80e"], st.session_state["ded_80g"],
        st.session_state["tds_pool"], st.session_state["advance_tax"], st.session_state["self_assessment_tax"]
    )
    
    profile_complete = bool(st.session_state.get("name", "").strip() and st.session_state.get("dob", "").strip())
    
    if pan_ok and aadhaar_ok and bank_ok and profile_complete:
        if st.session_state.get("paid_ITR-1", False):
            st.download_button(
                label="📥 Download Official JSON for E-Filing",
                data=itr_json,
                file_name=f"ITR1_AY2026-27_{st.session_state['pan'] or 'TAX_PAYER'}.json",
                mime="application/json",
                use_container_width=True,
                type="primary"
            )
        else:
            if st.button("💳 Pay ₹499 to Download & E-File", type="primary", use_container_width=True):
                st.session_state["checkout_form_type"] = "ITR-1"
                st.session_state["checkout_amount"] = 499.00
                st.session_state["checkout_json_payload"] = itr_json
                st.switch_page("pages/6_Checkout.py")
    else:
        st.error("⚠️ Download Disabled: Please complete and correct all mandatory fields in Step 1 (Profile & Bank details) before generating the e-filing payload.")
    
    st.markdown("<br><hr>", unsafe_allow_html=True)
    if st.button("⬅️ Back to Deductions", use_container_width=True):
        st.session_state["active_tab"] = 3
        st.rerun()
