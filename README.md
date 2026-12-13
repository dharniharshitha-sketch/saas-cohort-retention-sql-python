# SaaS Revenue, Cohort Retention & Churn Driver Pipeline (SQL + Python)

An end-to-end Data Analyst portfolio project simulating a B2B SaaS subscription business. The pipeline builds a normalized 3-table relational database in **SQLite**, executes analytical **SQL queries (CTEs, multi-table JOINs, CASE segmentation)** via Python, and outputs executive CSV reports and retention visuals.

## Business Problem & Objectives
1. **Channel Unit Economics:** Which acquisition channels bring high-LTV customers versus high-churn signups?
2. **Behavioral Churn Drivers:** How strongly does weekly product engagement (`weekly_logins`) predict subscription cancellation?
3. **Cohort Retention:** How well do monthly signup cohorts (`2026-01` through `2026-06`) retain over time?

## Database Schema (`saas_analytics.db`)
- **`users`**: `user_id` (PK), `signup_month`, `acquisition_channel`, `company_size`
- **`subscriptions`**: `sub_id` (PK), `user_id` (FK), `plan_tier`, `mrr_inr`, `status`, `active_months`
- **`feature_usage`**: `log_id` (PK), `user_id` (FK), `weekly_logins`, `reports_exported`, `support_tickets`

## Key Analytical Findings & Recommendations
- **Activation Threshold:** Users logging in **0–2 times/week** churn at roughly **3x–4x the rate** of Power Users (`8+ logins/wk`). *Recommendation:* Trigger automated onboarding walkthroughs if a user has fewer than 3 logins in their first 14 days.
- **Channel Quality:** `Cold Outbound` exhibits noticeably higher churn and lower realized LTV than `Referral` and `Organic Search`. *Recommendation:* Reallocate top-of-funnel ad spend toward referral incentives and high-intent search terms.

## Tech Stack
- **SQL (SQLite3):** Schema design, Foreign Keys, Common Table Expressions (`WITH`), `CASE WHEN` bucketing, and multi-table `JOIN`s.
- **Python (Pandas & Matplotlib):** Automated ETL execution, DataFrame reporting, and multi-panel executive visualization.

## How to Run
```bash
pip install pandas matplotlib
python cohort_pipeline.py