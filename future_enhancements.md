# Future Enhancements Priority List

To successfully scale this application from a local prototype to a commercial SaaS product, development should follow this prioritized, phased approach:

## 🔴 Phase 1: High Priority (Launch & Monetization Blockers)
*These must be built before launching the app to the public.*

1. **Database & Persistent Storage**
   - **Why:** Currently, if a user refreshes the page, their tax data is wiped. You must implement a database (e.g., PostgreSQL or MongoDB) to save user sessions.
2. **User Authentication System**
   - **Why:** Users need to be able to create an account (via Google OAuth or Email/OTP) so they can log in, view past returns, and securely save their PAN and Aadhaar details.
3. **Payment Gateway Integration (Razorpay / Stripe)**
   - **Why:** If the goal is commercial, you must implement a paywall before the user is allowed to download the final `ITR-1 JSON` file or view the optimal regime breakdown.
4. **Deploy to Scalable Cloud (AWS / GCP)**
   - **Why:** The app must be moved off a local machine/Streamlit Cloud to a dedicated cloud server capable of handling multiple concurrent users during peak tax season.

---

## 🟡 Phase 2: Medium Priority (Growth & User Experience)
*Build these to capture more users and reduce customer support tickets.*

1. **Multi-Document Support & Form 26AS Parsing**
   - **Why:** Many users switch jobs and have multiple Form 16s. The app must allow them to upload 2-3 PDFs, aggregate the gross incomes, and apply the ₹75,000 standard deduction only once. Parsing Form 26AS will ensure their TDS matches government records.
2. **LLM-Powered OCR Engine**
   - **Why:** Form 16 layouts vary wildly between companies. Upgrading the rigid Regex parser to an LLM (Large Language Model) will ensure 99% accuracy on highly distorted or custom-formatted PDFs.
3. **Capital Gains Module (ITR-2)**
   - **Why:** A massive portion of salaried individuals now trade stocks or crypto. Adding a parser for standard broker P&L statements (Zerodha, Groww) to calculate STCG/LTCG will drastically expand your total addressable market.
4. **PDF Report Generation**
   - **Why:** Users love visual receipts. Generate a beautiful, downloadable PDF summary report comparing their Old vs. New regime savings.

---

## 🟢 Phase 3: Low Priority (Enterprise & Seamless Integration)
*Long-term goals for establishing market dominance.*

1. **Direct E-Filing via ERI APIs**
   - **Why:** Currently, users must download a JSON and upload it to the ITD portal themselves. By registering as an e-Return Intermediary (ERI) with the government, you can let them file directly from your app with an Aadhaar OTP.
2. **Frontend Framework Migration (Next.js)**
   - **Why:** Streamlit is excellent for prototyping, but a custom React/Next.js frontend will offer superior mobile responsiveness, faster load times, and greater UI flexibility.
3. **B2B Tax Professional Dashboard**
   - **Why:** Build a separate dashboard allowing Chartered Accountants (CAs) to bulk-upload Form 16s and manage hundreds of client filings from a single interface.
