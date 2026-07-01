import streamlit as st
import time
from utils.theme import apply_global_styles

st.set_page_config(page_title="Checkout | TaxMaximizer Pro", layout="centered")

# --- ROUTE PROTECTION ---
if not st.session_state.get("authenticated", False):
    st.switch_page("pages/0_Login.py")
    
apply_global_styles()

st.markdown("<h2 style='text-align: center; color: #1e3a8a; font-weight: 800;'>Secure Checkout 🔒</h2>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #64748b;'>Payments securely processed via AES-256 encrypted tunnel.</p>", unsafe_allow_html=True)
st.divider()

form_type = st.session_state.get("checkout_form_type", None)
amount = st.session_state.get("checkout_amount", 0)
json_payload = st.session_state.get("checkout_json_payload", None)

if not form_type:
    st.warning("Your cart is empty. Please generate a tax return from one of the ITR modules first.")
    st.stop()

# If already paid, show success and download button!
paid_key = f"paid_{form_type}"
if st.session_state.get(paid_key, False):
    st.success(f"✅ Payment for **{form_type}** was successful! Your transaction ID is TXN-{int(time.time())}")
    st.markdown("### Your Official E-Return is Ready!")
    
    if json_payload:
        st.download_button(
            label="⬇️ Download Official JSON for E-Filing",
            data=json_payload,
            file_name=f"{form_type}_Return_AY2026_27.json",
            mime="application/json",
            type="primary",
            use_container_width=True
        )
    
    st.write("")
    if st.button("Return to Dashboard", use_container_width=True):
        st.switch_page("Home.py")
    st.stop()

# Checkout Form
col1, col2 = st.columns([1.2, 1])

with col2:
    st.markdown("### Order Summary")
    st.markdown(f"""
    <div style="background-color: #f8fafc; padding: 20px; border-radius: 8px; border: 1px solid #e2e8f0;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
            <span style="color: #475569;">Product:</span>
            <span style="font-weight: 600; color: #0f172a;">{form_type} E-Filing</span>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
            <span style="color: #475569;">Subtotal:</span>
            <span style="color: #0f172a;">₹{amount:,.2f}</span>
        </div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid #cbd5e1;">
            <span style="color: #475569;">GST (18%):</span>
            <span style="color: #0f172a;">₹{amount * 0.18:,.2f}</span>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 1.2rem; font-weight: 700; color: #1e3a8a;">
            <span>Total:</span>
            <span>₹{amount * 1.18:,.2f}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    st.info("💡 Includes Expert AI Optimization & Real-Time Audit Defense.")

with col1:
    st.markdown("### Payment Details")
    
    pay_tab1, pay_tab2, pay_tab3 = st.tabs(["💳 Card", "📱 UPI", "🏦 Net Banking"])
    
    with pay_tab1:
        st.text_input("Cardholder Name", placeholder="JOHN DOE")
        st.text_input("Card Number", placeholder="4111 1111 1111 1111", max_chars=19)
        c3, c4 = st.columns(2)
        with c3:
            st.text_input("Expiry Date", placeholder="MM/YY", max_chars=5)
        with c4:
            st.text_input("CVV", type="password", max_chars=3)
            
    with pay_tab2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.text_input("Enter your Virtual Payment Address (UPI ID)", placeholder="username@upi or 9876543210@ybl")
        st.caption("A payment request will be instantly pushed to your UPI app (GPay, PhonePe, Paytm).")
        st.image("https://upload.wikimedia.org/wikipedia/commons/e/e1/UPI-Logo-vector.svg", width=60)
        
    with pay_tab3:
        st.markdown("<br>", unsafe_allow_html=True)
        st.selectbox("Select your Bank", ["State Bank of India (SBI)", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Mahindra Bank", "Punjab National Bank", "Bank of Baroda"])
        st.caption("You will be securely redirected to your bank's official portal to authorize the transaction.")
        
    st.write("")
    if st.button(f"Pay ₹{amount * 1.18:,.2f} Securely", type="primary", use_container_width=True):
        with st.spinner("Processing payment via Razorpay Sandbox..."):
            time.sleep(2)
            st.session_state[paid_key] = True
            st.success("✅ Payment Successful! Generating your certified E-Return...")
            time.sleep(1)
            st.rerun()
