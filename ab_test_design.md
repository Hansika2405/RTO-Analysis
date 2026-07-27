# A/B Test Design: Partial Prepaid Nudge for High-Risk COD Orders

## 1. Executive Summary
* **Problem:** Cash-on-Delivery (COD) orders from first-time customers in tier-3 and tier-2 cities exhibit an RTO (Return-to-Origin) rate exceeding 32%, draining operating margins through double shipping costs (forward + reverse) and restocking overhead.
* **Proposed Intervention:** Introduce a **Partial Prepaid Nudge** at checkout. For first-time customers in the top 20 highest-RTO pincodes choosing COD, they must pay a nominal shipping deposit (e.g., ₹99, refundable or adjusted in the final cash payment at delivery) to confirm the order.
* **Objective:** Reduce RTO rate by 5 percentage points in the target segment while keeping checkout drop-off within a manageable limit, thereby increasing Net Realized Revenue.

---

## 2. Hypothesis Framework
* **Null Hypothesis ($H_0$):** Requiring a ₹99 partial prepaid deposit for first-time COD orders in high-RTO pincodes has no effect on the RTO rate ($p_{\text{treatment}} = p_{\text{control}}$).
* **Alternative Hypothesis ($H_1$):** The partial prepaid deposit reduces the RTO rate by at least 5 percentage points ($p_{\text{treatment}} < p_{\text{control}} - 0.05$).
* **Mechanism:** The deposit acts as a commitment nudge, filtering out low-intent buyers, incorrect phone numbers, and addresses, and increasing customer "skin in the game" to accept delivery.

---

## 3. Experiment Setup & Target Cohort
* **Target Cohort:** 
  * Customers placing their **first order** (prior orders count = 0).
  * Delivery address located in one of the **top 20 high-RTO pincodes** identified by SQL Query 18.
  * Payment method selected: **Cash on Delivery (COD)**.
* **Randomization Unit:** User ID (or Device ID/Session Cookie for non-logged-in visitors) at checkout initiation.
* **Split Ratio:** 50% Control (Standard COD) vs. 50% Treatment (₹99 Partial Prepaid Deposit).
* **Treatment UI Nudge:** 
  > *"To ensure delivery speed and protect against courier rejection, a refundable ₹99 confirmation deposit is required for your first COD order. This amount will be deducted from your final COD invoice at your doorstep."*

---

## 4. Metrics Framework

### Primary Metric (Decision Metric)
* **Shipped-to-RTO Rate (%):** 
  $$\text{RTO Rate} = \frac{\text{RTO Orders}}{\text{Total Shipped Orders}}$$
  * *Target:* Reduce from 32% (baseline) to 27% (MDE = 5%).

### Secondary / Guardrail Metrics (Check for negative side effects)
1. **Checkout-to-Order Conversion Rate (%):**
   $$\text{Conversion Rate} = \frac{\text{Completed Orders}}{\text{Checkout Initiations}}$$
   * *Risk:* Customers might abandon checkouts when asked to pay prepaid.
   * *Tolerance:* A drop-off of $\leq 10\%$ in order volume is acceptable if offset by RTO savings.
2. **Net Realized Revenue per Checkout (INR):**
   $$\text{Net Revenue per Checkout} = \frac{\text{Delivered Order Value} - \text{Reverse Logistics Cost}}{\text{Checkout Initiations}}$$
   * This is the ultimate financial arbitrator. It ensures we aren't just saving shipping costs by destroying order volume.
3. **Customer Support Ticket Rate (%):**
   $$\text{Ticket Rate} = \frac{\text{Support Tickets Prior to Delivery}}{\text{Shipped Orders}}$$
   * *Risk:* Increase in customer complaints regarding deposit refunds or payment issues.

---

## 5. Sample Size & Duration Calculation

Using a standard two-proportion power analysis formula to detect a change from 32% (baseline) to 27% (treatment) RTO rate:

* **Inputs:**
  * Baseline RTO rate ($p_1$): $0.32$
  * Expected Treatment RTO rate ($p_2$): $0.27$
  * Minimum Detectable Effect (MDE): $5.0\%$ (or $0.05$)
  * Statistical Power ($1 - \beta$): $80\%$ ($Z_{\beta} = 0.84$)
  * Significance Level ($\alpha$): $5\%$ two-tailed ($Z_{\alpha/2} = 1.96$)

* **Sample Size Formula:**
  $$n = \frac{(Z_{\alpha/2} + Z_{\beta})^2 \cdot [p_1(1-p_1) + p_2(1-p_2)]}{(p_1 - p_2)^2}$$
  $$n = \frac{(1.96 + 0.84)^2 \cdot [0.32(0.68) + 0.27(0.73)]}{(0.05)^2}$$
  $$n = \frac{7.84 \cdot [0.2176 + 0.1971]}{0.0025}$$
  $$n = \frac{7.84 \cdot 0.4147}{0.0025} = 1,301\text{ users per group}$$

* **Total Sample Required:** $2,602$ checkouts in the target cohort.
* **Duration Sizing:** 
  * Based on SQL Query 18, first-order COD checkouts in the top-20 pincodes account for approximately $3.5\%$ of platform volume (about 420 orders per month in our simulated dataset of 12,000 orders/yr).
  * At a run rate of 420 orders/month, accumulating 2,600 orders will take **approx. 6 months** if run purely on the simulated scale. 
  * *Operational recommendation:* To run this test within **4 weeks**, we must either expand the targeting from the top 20 pincodes to the top 50 pincodes (increasing the cohort volume), or accept a larger MDE (e.g. 10%), which reduces the required sample size to ~330 per group (660 total), achievable in 6 weeks.

---

## 6. Guardrails & Rollback Criteria
To prevent business damage, the experiment will automatically trigger a rollback and alert the Product team if any of the following conditions are met during the first 7 days:
1. **Checkout Conversion Drop:** Checkout-to-order conversion rate in the Treatment group drops by more than **15%** relative to Control.
2. **Gross Order Value (GOV) Contraction:** Total order value in the Treatment group decreases by more than **12%** compared to Control.
3. **Support System Saturation:** Support tickets regarding "checkout payment errors" or "prepaid refund queries" increase by more than **3x** the baseline rate.
4. **Integration Failures:** Payment gateway success rate for the ₹99 deposit falls below **95%**.
