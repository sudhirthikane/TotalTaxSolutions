def calculate_tax_detailed(regime, is_senior, gross_sal, exempt_allowances, professional_tax,
                           hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                           inc_savings, inc_deposits, inc_dividends, inc_misc,
                           ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g,
                           stcg=0.0, ltcg=0.0, presumptive_income=0.0, business_income=0.0):
    
    # 1. Income from Salary
    if regime == "OLD":
        net_salary = max(0.0, gross_sal - exempt_allowances)
        salary_standard_deduction = 50000.0 if net_salary > 0 else 0.0
        income_salary = max(0.0, net_salary - salary_standard_deduction - professional_tax)
    else:
        # New regime (FY 2025-26 / AY 2026-27): standard deduction is 75,000
        salary_standard_deduction = 75000.0 if gross_sal > 0 else 0.0
        income_salary = max(0.0, gross_sal - salary_standard_deduction)
        
    # 2. Income from House Property
    nav_letout = max(0.0, hp_rent - hp_taxes)
    std_ded_letout = 0.3 * nav_letout
    income_hp_letout = nav_letout - std_ded_letout - hp_loan_letout
    
    if regime == "OLD":
        income_hp_self = -min(200000.0, hp_loan_self)
    else:
        income_hp_self = 0.0
        
    income_house_property = income_hp_letout + income_hp_self
    
    hp_loss_to_set_off = 0.0
    if income_house_property < 0:
        if regime == "OLD":
            hp_loss_to_set_off = max(-200000.0, income_house_property)
        else:
            hp_loss_to_set_off = 0.0
            
    else:
        hp_loss_to_set_off = income_house_property
        
    # 3. Income from Other Sources & Business
    income_other = inc_savings + inc_deposits + inc_dividends + inc_misc
    
    # 4. Gross Total Income (GTI)
    gti = income_salary + hp_loss_to_set_off + income_other + presumptive_income + business_income
    
    # 5. Deductions (Chapter VI-A)
    total_deductions = 0.0
    if regime == "OLD":
        allowed_80c = min(150000.0, ded_80c)
        
        limit_80d_self = 50000.0 if is_senior else 25000.0
        limit_80d_parents = 50000.0
        allowed_80d = min(limit_80d_self, ded_80d_self) + min(limit_80d_parents, ded_80d_parents)
        
        allowed_80ccd1b = min(50000.0, ded_80ccd1b)
        allowed_nps_emp = min(0.1 * gross_sal, nps_emp)
        allowed_80e = ded_80e
        allowed_80g = min(0.1 * gti, ded_80g)
        
        if is_senior:
            allowed_80ttb = min(50000.0, inc_savings + inc_deposits)
            allowed_80tta = 0.0
        else:
            allowed_80tta = min(10000.0, inc_savings)
            allowed_80ttb = 0.0
            
        total_deductions = allowed_80c + allowed_80d + allowed_80ccd1b + allowed_nps_emp + allowed_80e + allowed_80g + allowed_80tta + allowed_80ttb
    else:
        allowed_nps_emp = min(0.1 * gross_sal, nps_emp)
        total_deductions = allowed_nps_emp
        
    # 6. Gross Total Income and Taxable Income
    gti = gti + stcg + ltcg
    
    # Deductions cannot be claimed against Special Rate Income (STCG 111A / LTCG 112A)
    taxable_slab_income = max(0.0, gti - stcg - ltcg - total_deductions)
    
    # 7. Tax Slabs (Standard Rates)
    slab_tax = 0.0
    if regime == "NEW":
        if taxable_slab_income > 400000:
            slab_tax += min(taxable_slab_income - 400000, 400000) * 0.05
        if taxable_slab_income > 800000:
            slab_tax += min(taxable_slab_income - 800000, 400000) * 0.10
        if taxable_slab_income > 1200000:
            slab_tax += min(taxable_slab_income - 1200000, 400000) * 0.15
        if taxable_slab_income > 1600000:
            slab_tax += min(taxable_slab_income - 1600000, 400000) * 0.20
        if taxable_slab_income > 2000000:
            slab_tax += min(taxable_slab_income - 2000000, 400000) * 0.25
        if taxable_slab_income > 2400000:
            slab_tax += (taxable_slab_income - 2400000) * 0.30
            
        # Rebate 87A (Simplified check based on total income)
        if (taxable_slab_income + stcg + ltcg) <= 1200000:
            slab_tax = 0.0
        elif taxable_slab_income > 1200000:
            excess_income = taxable_slab_income - 1200000
            if slab_tax > excess_income:
                slab_tax = excess_income
    else:
        exemption_limit = 300000.0 if is_senior else 250000.0
        
        if taxable_slab_income > exemption_limit:
            slab_tax += min(taxable_slab_income - exemption_limit, 500000.0 - exemption_limit) * 0.05
        if taxable_slab_income > 500000:
            slab_tax += min(taxable_slab_income - 500000, 500000) * 0.20
        if taxable_slab_income > 1000000:
            slab_tax += (taxable_slab_income - 1000000) * 0.30
            
        if (taxable_slab_income + stcg + ltcg) <= 500000:
            slab_tax = 0.0
            
    # Capital Gains Special Tax Rates (FY 2024-25 onwards)
    stcg_tax = stcg * 0.20
    ltcg_tax = max(0.0, ltcg - 125000) * 0.125
    special_tax = stcg_tax + ltcg_tax
    
    tax = slab_tax + special_tax
            
    # 8. Health & Education Cess
    cess = round(tax * 0.04, 2)
    total_tax = round(tax + cess, 2)
    
    return {
        "net_salary": income_salary,
        "hp_income": hp_loss_to_set_off,
        "other_sources": income_other,
        "gti": gti,
        "deductions": total_deductions,
        "taxable_income": taxable_slab_income + stcg + ltcg,
        "tax_before_cess": tax,
        "cess": cess,
        "total_tax": total_tax
    }

def generate_recommendations(is_senior, gross_sal, exempt_allowances, professional_tax,
                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                             ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g):
    
    res_old = calculate_tax_detailed("OLD", is_senior, gross_sal, exempt_allowances, professional_tax,
                                     hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                     inc_savings, inc_deposits, inc_dividends, inc_misc,
                                     ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
                                     
    res_new = calculate_tax_detailed("NEW", is_senior, gross_sal, exempt_allowances, professional_tax,
                                     hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                     inc_savings, inc_deposits, inc_dividends, inc_misc,
                                     ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
    
    recs = []
    
    # 1. 80C Gap
    if ded_80c < 150000:
        gap = 150000 - ded_80c
        res_old_opt = calculate_tax_detailed("OLD", is_senior, gross_sal, exempt_allowances, professional_tax,
                                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                                             150000, ded_80d_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
        saved = res_old["total_tax"] - res_old_opt["total_tax"]
        if saved > 0:
            recs.append({
                "category": "Section 80C (PPF, ELSS, EPF, Life Insurance)",
                "action": f"Invest an additional ₹{gap:,.0f} in tax-saving financial instruments u/s 80C.",
                "tax_saving": saved,
                "regime": "OLD"
            })
            
    # 2. NPS 80CCD(1B) Gap
    if ded_80ccd1b < 50000:
        gap = 50000 - ded_80ccd1b
        res_old_opt = calculate_tax_detailed("OLD", is_senior, gross_sal, exempt_allowances, professional_tax,
                                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                                             ded_80c, ded_80d_self, ded_80d_parents, 50000, nps_emp, ded_80e, ded_80g)
        saved = res_old["total_tax"] - res_old_opt["total_tax"]
        if saved > 0:
            recs.append({
                "category": "Section 80CCD(1B) (National Pension Scheme - Additional)",
                "action": f"Contribute ₹{gap:,.0f} more to NPS to claim exclusive additional deductions.",
                "tax_saving": saved,
                "regime": "OLD"
            })
            
    # 3. 80D Gap
    limit_self = 50000.0 if is_senior else 25000.0
    if ded_80d_self < limit_self:
        gap = limit_self - ded_80d_self
        res_old_opt = calculate_tax_detailed("OLD", is_senior, gross_sal, exempt_allowances, professional_tax,
                                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                                             ded_80c, limit_self, ded_80d_parents, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
        saved = res_old["total_tax"] - res_old_opt["total_tax"]
        if saved > 0:
            recs.append({
                "category": "Section 80D (Health Insurance - Self/Family)",
                "action": f"Acquire health insurance or claim premium payments up to ₹{limit_self:,.0f} (Gap: ₹{gap:,.0f}).",
                "tax_saving": saved,
                "regime": "OLD"
            })
            
    if ded_80d_parents < 50000:
        gap = 50000 - ded_80d_parents
        res_old_opt = calculate_tax_detailed("OLD", is_senior, gross_sal, exempt_allowances, professional_tax,
                                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                                             ded_80c, ded_80d_self, 50000, ded_80ccd1b, nps_emp, ded_80e, ded_80g)
        saved = res_old["total_tax"] - res_old_opt["total_tax"]
        if saved > 0:
            recs.append({
                "category": "Section 80D (Health Insurance - Parents)",
                "action": f"Buy health insurance / pay medical expenses for senior parents up to ₹50,000 (Gap: ₹{gap:,.0f}).",
                "tax_saving": saved,
                "regime": "OLD"
            })

    # 4. Employer NPS contribution (allowed in BOTH regimes)
    if nps_emp == 0 and gross_sal > 0:
        est_contribution = 0.1 * gross_sal
        res_new_opt = calculate_tax_detailed("NEW", is_senior, gross_sal, exempt_allowances, professional_tax,
                                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                                             ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, est_contribution, ded_80e, ded_80g)
        saved_new = res_new["total_tax"] - res_new_opt["total_tax"]
        
        res_old_opt = calculate_tax_detailed("OLD", is_senior, gross_sal, exempt_allowances, professional_tax,
                                             hp_rent, hp_taxes, hp_loan_self, hp_loan_letout,
                                             inc_savings, inc_deposits, inc_dividends, inc_misc,
                                             ded_80c, ded_80d_self, ded_80d_parents, ded_80ccd1b, est_contribution, ded_80e, ded_80g)
        saved_old = res_old["total_tax"] - res_old_opt["total_tax"]
        
        if saved_new > 0 or saved_old > 0:
            recs.append({
                "category": "Section 80CCD(2) (Employer NPS - Joint Scheme)",
                "action": f"Ask your employer to route 10% of basic salary (est. ₹{est_contribution:,.0f}) to NPS. This is exempt under BOTH regimes.",
                "tax_saving": max(saved_new, saved_old),
                "regime": "BOTH"
            })
            
    # 5. Regime Transition Note
    if res_new["total_tax"] < res_old["total_tax"]:
        diff = res_old["total_tax"] - res_new["total_tax"]
        recs.append({
            "category": "Regime Selection",
            "action": f"Opt for the New Tax Regime, which is currently ₹{diff:,.0f} cheaper without adjustments.",
            "tax_saving": diff,
            "regime": "NEW"
        })
    elif res_old["total_tax"] < res_new["total_tax"]:
        diff = res_new["total_tax"] - res_old["total_tax"]
        recs.append({
            "category": "Regime Selection",
            "action": f"Opt for the Old Tax Regime, which is currently ₹{diff:,.0f} cheaper due to your deductions.",
            "tax_saving": diff,
            "regime": "OLD"
        })

    return recs

def calculate_firm_tax(net_profit, remuneration_paid):
    """
    Calculates tax for a Partnership Firm or LLP.
    """
    # 1. Section 40(b) limits for Book Profit
    book_profit = max(0.0, net_profit)
    
    # Calculate Max Allowable Remuneration
    if book_profit <= 300000:
        max_remuneration = max(150000.0, book_profit * 0.90)
    else:
        max_remuneration = (300000 * 0.90) + (book_profit - 300000) * 0.60
        
    allowed_remuneration = min(remuneration_paid, max_remuneration)
    
    # 2. Taxable Income
    taxable_income = max(0.0, net_profit - allowed_remuneration)
    
    # 3. Tax Calculation (30% flat)
    tax = taxable_income * 0.30
    
    # 4. Surcharge (12% if taxable income > 1 Crore)
    surcharge = 0.0
    if taxable_income > 10000000:
        surcharge = tax * 0.12
        
    tax_with_surcharge = tax + surcharge
    
    # 5. Cess (4%)
    cess = tax_with_surcharge * 0.04
    
    total_tax = tax_with_surcharge + cess
    
    return {
        "book_profit": book_profit,
        "max_remuneration": max_remuneration,
        "allowed_remuneration": allowed_remuneration,
        "taxable_income": taxable_income,
        "base_tax": tax,
        "surcharge": surcharge,
        "cess": cess,
        "total_tax": total_tax
    }
