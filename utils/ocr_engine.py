import re
import io
from pypdf import PdfReader
import pymupdf as fitz
import pytesseract
from PIL import Image
import streamlit as st

def extract_text_from_pdf(uploaded_file):
    try:
        uploaded_file.seek(0)
        reader = PdfReader(uploaded_file)
        text = "".join([p.extract_text() or "" for p in reader.pages])
        
        # If the extracted text is very short or empty, it is likely a scanned PDF
        if len(text.strip()) < 50:
            with st.spinner("✨ Scanned PDF detected! Running high-resolution Tesseract OCR. This might take a moment..."):
                text = ""
                uploaded_file.seek(0)
                file_bytes = uploaded_file.read()
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                
                for page in doc:
                    # Render page to an image (2x zoom for higher OCR resolution)
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    # Perform OCR using Tesseract
                    page_text = pytesseract.image_to_string(img)
                    text += page_text + "\n"
                    
                uploaded_file.seek(0)
            
        return text
    except Exception as e:
        st.error(f"Error reading PDF with OCR: {e}")
        return ""

def parse_form16_text(text):
    parsed = {}
    
    # 1. Gross Salary
    gross_patterns = [
        r'17\(1\)\s*\(a\)?\s*([\d,]+(?:\.\d{1,2})?)',
        r'Salary\s+as\s+per\s+provisions\s+contained\s+in\s+section\s+17\(1\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Salary\s+as\s+per\s+provisions\s+of\s+section\s+17\(1\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Income\s+under\s+the\s+head\s+Salaries.*?([\d,]+(?:\.\d{1,2})?)',
        r'Gross\s+Salary.*?([\d,]+(?:\.\d{1,2})?)',
        r'Gross\s+Total\s+Income.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in gross_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['gross'] = float(match.group(1).replace(',', ''))
            break
            
    # 2. TDS
    tds_patterns = [
        r'(?:Total\s+TDS|Tax\s+Deposited|Total\s+Tax\s+Deducted|Tax\s+deducted\s+at\s+source|TDS\s+Deposited).*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in tds_patterns:
        matches = re.findall(p, text, re.IGNORECASE)
        if matches:
            parsed['tds_pool'] = max([float(v.replace(',', '')) for v in matches])
            break

    # 3. 80C
    c_patterns = [
        r'Section\s+80C.*?([\d,]+(?:\.\d{1,2})?)',
        r'Sec\s+80C.*?([\d,]+(?:\.\d{1,2})?)',
        r'80C.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in c_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['ded_80c_elss_ppf'] = float(match.group(1).replace(',', ''))
            break

    # 4. 80D
    d_patterns = [
        r'Section\s+80D.*?([\d,]+(?:\.\d{1,2})?)',
        r'Sec\s+80D.*?([\d,]+(?:\.\d{1,2})?)',
        r'80D.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in d_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['ded_80d_self'] = float(match.group(1).replace(',', ''))
            break

    # 5. HRA
    hra_patterns = [
        r'10\(13A\).*?([\d,]+(?:\.\d{1,2})?)',
        r'House\s+Rent\s+Allowance.*?([\d,]+(?:\.\d{1,2})?)',
        r'Allowance\s+in\s+respect\s+of\s+house\s+rent.*?([\d,]+(?:\.\d{1,2})?)',
        r'HRA.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in hra_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['exempt_allowances'] = float(match.group(1).replace(',', ''))
            break

    # 6. Home Loan Interest (Section 24)
    loan_patterns = [
        r'24\(b\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Section\s+24\(b\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Interest\s+on\s+borrowed\s+capital.*?([\d,]+(?:\.\d{1,2})?)',
        r'Interest\s+payable\s+on\s+borrowed\s+capital.*?([\d,]+(?:\.\d{1,2})?)',
        r'Interest\s+on\s+house\s+property.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in loan_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['hp_loan_interest_self'] = float(match.group(1).replace(',', ''))
            break

    # 7. NPS Employer Component (80CCD(2))
    nps_patterns = [
        r'80CCD\(2\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Section\s+80CCD\(2\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Sec\s+80CCD\(2\).*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in nps_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['nps_emp'] = float(match.group(1).replace(',', ''))
            break

    # 8. NPS Self Component (80CCD(1B))
    nps1b_patterns = [
        r'80CCD\(1B\).*?([\d,]+(?:\.\d{1,2})?)',
        r'Section\s+80CCD\(1B\).*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in nps1b_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['ded_80ccd1b'] = float(match.group(1).replace(',', ''))
            break

    # 9. Professional Tax
    pt_patterns = [
        r'Professional\s+Tax.*?([\d,]+(?:\.\d{1,2})?)',
        r'Tax\s+on\s+Employment.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in pt_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['professional_tax'] = float(match.group(1).replace(',', ''))
            break

    # 10. Savings Interest (Other Income)
    savings_patterns = [
        r'Savings\s+Interest.*?([\d,]+(?:\.\d{1,2})?)',
        r'Interest\s+on\s+Savings.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in savings_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['other_inc_savings'] = float(match.group(1).replace(',', ''))
            break

    # 11. EPF u/s 80C
    epf_patterns = [
        r'EPF.*?([\d,]+(?:\.\d{1,2})?)',
        r'Provident\s+Fund.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in epf_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['ded_80c_epf'] = float(match.group(1).replace(',', ''))
            break

    return parsed

def parse_form16a_16b_text(text):
    parsed = {}
    
    # 1. TDS Deposited/Deducted
    tds_patterns = [
        r'Total\s+tax\s+(?:deducted|deposited).*?([\d,]+(?:\.\d{1,2})?)',
        r'Amount\s+of\s+tax\s+deducted.*?([\d,]+(?:\.\d{1,2})?)',
        r'Tax\s+Deducted\s+at\s+Source.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in tds_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['tds_pool'] = float(match.group(1).replace(',', ''))
            break
            
    # 2. Amount Paid/Credited (Other Income - FD/Deposits interest or transaction value)
    amount_patterns = [
        r'Total\s+amount\s+paid\s*/\s*credited.*?([\d,]+(?:\.\d{1,2})?)',
        r'Amount\s+paid\s*/\s*credited.*?([\d,]+(?:\.\d{1,2})?)',
        r'Gross\s+Amount\s+Paid.*?([\d,]+(?:\.\d{1,2})?)',
        r'Transaction\s+Value.*?([\d,]+(?:\.\d{1,2})?)',
        r'Purchase\s+Price.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in amount_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            parsed['other_income'] = float(match.group(1).replace(',', ''))
            break
            
    return parsed

def parse_broker_pl_statement(text):
    parsed = {
        'stcg': 0.0,
        'ltcg': 0.0,
        'intraday': 0.0,
        'fno': 0.0
    }
    
    # 1. Short Term Capital Gains (STCG)
    stcg_patterns = [
        r'Short\s*Term\s*Capital\s*Gain.*?([\d,]+(?:\.\d{1,2})?)',
        r'STCG.*?([\d,]+(?:\.\d{1,2})?)',
        r'Realized\s*STCG.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in stcg_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            # Check if there's a minus sign preceding it in a broader context if needed
            val_str = match.group(1).replace(',', '')
            parsed['stcg'] = float(val_str)
            break
            
    # 2. Long Term Capital Gains (LTCG)
    ltcg_patterns = [
        r'Long\s*Term\s*Capital\s*Gain.*?([\d,]+(?:\.\d{1,2})?)',
        r'LTCG.*?([\d,]+(?:\.\d{1,2})?)',
        r'Realized\s*LTCG.*?([\d,]+(?:\.\d{1,2})?)'
    ]
    for p in ltcg_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            val_str = match.group(1).replace(',', '')
            parsed['ltcg'] = float(val_str)
            break
            
    # 3. Intraday / Speculative
    intra_patterns = [
        r'Intraday\s*(?:Profit|Loss|P&L).*?(-?[\d,]+(?:\.\d{1,2})?)',
        r'Speculative\s*(?:Profit|Loss|P&L).*?(-?[\d,]+(?:\.\d{1,2})?)'
    ]
    for p in intra_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            val_str = match.group(1).replace(',', '')
            parsed['intraday'] = float(val_str)
            break
            
    # 4. F&O (Futures & Options)
    fno_patterns = [
        r'F&O\s*(?:Profit|Loss|P&L).*?(-?[\d,]+(?:\.\d{1,2})?)',
        r'Futures\s*&\s*Options.*?(-?[\d,]+(?:\.\d{1,2})?)'
    ]
    for p in fno_patterns:
        match = re.search(p, text, re.IGNORECASE | re.DOTALL)
        if match:
            val_str = match.group(1).replace(',', '')
            parsed['fno'] = float(val_str)
            break
            
    return parsed
