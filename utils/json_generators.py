import json
import datetime
from utils.tax_calculators import calculate_tax_detailed

def generate_itr1_json(is_senior, name, pan, aadhaar, dob, filing_section, bank_name, ifsc_code, account_number,
                       gross, exempt_allowances, professional_tax, hp_rent_received, hp_taxes_paid, hp_loan_interest_self, hp_loan_interest_letout,
                       other_inc_savings, other_inc_deposits, other_inc_dividends, other_inc_misc,
                       ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g,
                       tds_pool, advance_tax, self_assessment_tax):
                       
    res_new = calculate_tax_detailed("NEW", is_senior, gross, exempt_allowances, professional_tax,
                                     hp_rent_received, hp_taxes_paid, hp_loan_interest_self, hp_loan_interest_letout,
                                     other_inc_savings, other_inc_deposits, other_inc_dividends, other_inc_misc,
                                     ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
                                     
    res_old = calculate_tax_detailed("OLD", is_senior, gross, exempt_allowances, professional_tax,
                                     hp_rent_received, hp_taxes_paid, hp_loan_interest_self, hp_loan_interest_letout,
                                     other_inc_savings, other_inc_deposits, other_inc_dividends, other_inc_misc,
                                     ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
                                     
    selected_regime = "NEW" if res_new["total_tax"] <= res_old["total_tax"] else "OLD"
    selected_res = res_new if selected_regime == "NEW" else res_old
    
    itr_data = {
        "ITR": {
            "ITR1": {
                "CreationInfo": {
                    "SWVersionNo": "2025.1.0",
                    "SWCreatedBy": "TaxMaximizer Wizard",
                    "XMLCreatedBy": "TaxMaximizer Wizard",
                    "XMLCreationDate": str(datetime.date.today()),
                    "IntermediaryCity": "N/A"
                },
                "Form_ITR1": {
                    "FormName": "ITR-1",
                    "Description": "For individuals being a resident (other than not ordinarily resident) having total income upto Rs.50 lakh, having Income from Salaries, one house property, other sources (Interest etc.), and agricultural income upto Rs.5 thousand",
                    "AssessmentYear": "2025-26",
                    "SchemaVer": "1.0",
                    "PartA_GEN1": {
                        "PersonalInfo": {
                            "AssesseeName": {
                                "FirstName": name.split()[0] if name else "",
                                "SurNameOrOrgName": name.split()[-1] if name and len(name.split()) > 1 else (name if name else "")
                            },
                            "PAN": pan,
                            "AadhaarCardNo": aadhaar,
                            "DOB": dob,
                            "Status": "I"
                        },
                        "FilingStatus": {
                            "ReturnFileSec": filing_section,
                            "NewTxgRegime": "Yes" if selected_regime == "NEW" else "No"
                        }
                    },
                    "ITR1_IncomeDeductions": {
                        "GrossSalary": gross,
                        "SalaryExemptions": exempt_allowances,
                        "NetSalary": selected_res["net_salary"],
                        "DeductionUs16": 75000.0 if selected_regime == "NEW" else 50000.0,
                        "DeductionUs16ia": professional_tax,
                        "GrossRentReceived": hp_rent_received,
                        "TaxPaidToLocalAuth": hp_taxes_paid,
                        "AnnualValue": max(0.0, hp_rent_received - hp_taxes_paid),
                        "InterestPayable": hp_loan_interest_letout + hp_loan_interest_self,
                        "IncomeFromHP": selected_res["hp_income"],
                        "InterestIncome": other_inc_savings + other_inc_deposits,
                        "DividendIncome": other_inc_dividends,
                        "AnyOtherIncome": other_inc_misc,
                        "TotalOS": selected_res["other_sources"],
                        "GrossTotalIncome": selected_res["gti"],
                        "Us80C": ded_80c,
                        "Us80D": ded_80d_self + ded_80d_parents,
                        "Us80CCD1B": ded_80ccd1b,
                        "Us80CCD2": nps_emp,
                        "Us80E": ded_80e,
                        "Us80G": ded_80g,
                        "TotalDeductions": selected_res["deductions"]
                    },
                    "ITR1_TaxComputation": {
                        "TotalIncome": selected_res["taxable_income"],
                        "TaxPayableOnTI": selected_res["tax_before_cess"],
                        "HealthAndEducationCess": selected_res["cess"],
                        "GrossTaxLiability": selected_res["total_tax"],
                        "TotalTaxesPaid": tds_pool + advance_tax + self_assessment_tax,
                        "RefundDue": max(0.0, (tds_pool + advance_tax + self_assessment_tax) - selected_res["total_tax"]),
                        "BalTaxPayable": max(0.0, selected_res["total_tax"] - (tds_pool + advance_tax + self_assessment_tax))
                    },
                    "Refund": {
                        "BankAccountDtls": {
                            "AddtnlBankDetails": {
                                "BankName": bank_name,
                                "IFSCCode": ifsc_code,
                                "BankAccountNo": account_number,
                                "UseForRefund": "true"
                            }
                        }
                    },
                    "Verification": {
                        "Declaration": {
                            "AssesseeVerName": name,
                            "FatherName": "Not Provided",
                            "AssesseeVerPAN": pan,
                            "Capacity": "S",
                            "Date": str(datetime.date.today())
                        }
                    }
                }
            }
        }
    }
    return json.dumps(itr_data, indent=4)
