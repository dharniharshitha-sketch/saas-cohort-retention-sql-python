import sqlite3
import random
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# 1. BUILD RELATIONAL SQLITE DATABASE (3 Normalized Tables)
# ---------------------------------------------------------
conn = sqlite3.connect("saas_analytics.db")
cursor = conn.cursor()

cursor.executescript("""
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS subscriptions;
DROP TABLE IF EXISTS feature_usage;

CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    signup_month TEXT,
    acquisition_channel TEXT,
    company_size TEXT
);

CREATE TABLE subscriptions (
    sub_id INTEGER PRIMARY KEY,
    user_id INTEGER,
    plan_tier TEXT,
    mrr_inr REAL,
    status TEXT,
    active_months INTEGER,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE feature_usage (
    log_id INTEGER PRIMARY KEY,
    user_id INTEGER,
    weekly_logins INTEGER,
    reports_exported INTEGER,
    support_tickets INTEGER,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
""")

# ---------------------------------------------------------
# 2. POPULATE REALISTIC MULTI-TABLE DATA (600 Customers)
# ---------------------------------------------------------
random.seed(2026)
months = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
channels = ["Organic Search", "LinkedIn Ads", "Referral", "Cold Outbound"]
sizes = ["1-10", "11-50", "51-200"]
plans = {"Starter": 1499.0, "Growth": 3999.0, "Enterprise": 9999.0}

users_data, subs_data, usage_data = [], [], []

for uid in range(1, 601):
    s_month = random.choice(months)
    channel = random.choices(channels, weights=[0.35, 0.30, 0.20, 0.15])[0]
    c_size = random.choice(sizes)
    users_data.append((uid, s_month, channel, c_size))

    plan = random.choices(list(plans.keys()), weights=[0.50, 0.35, 0.15])[0]
    mrr = plans[plan]

    # Usage behavior drives churn probability
    logins = random.randint(0, 14)
    exports = random.randint(0, 20)
    tickets = random.randint(0, 5)
    usage_data.append((uid, uid, logins, exports, tickets))

    # Realistic churn logic: low logins + high support tickets = higher churn
    churn_prob = 0.12
    if logins <= 2:
        churn_prob += 0.38
    if tickets >= 3:
        churn_prob += 0.25
    if channel == "Cold Outbound":
        churn_prob += 0.12

    is_churned = random.random() < churn_prob
    status = "Churned" if is_churned else "Active"
    max_possible_months = 7 - int(s_month.split("-")[1])
    active_months = random.randint(1, max_possible_months) if is_churned else max_possible_months

    subs_data.append((uid, uid, plan, mrr, status, active_months))

cursor.executemany("INSERT INTO users VALUES (?, ?, ?, ?);", users_data)
cursor.executemany("INSERT INTO subscriptions VALUES (?, ?, ?, ?, ?, ?);", subs_data)
cursor.executemany("INSERT INTO feature_usage VALUES (?, ?, ?, ?, ?);", usage_data)
conn.commit()

# ---------------------------------------------------------
# 3. ANALYTICAL SQL QUERIES (CTEs, JOINs, Aggregations)
# ---------------------------------------------------------

# Query A: Acquisition Channel Unit Economics (LTV, Churn Rate, Active MRR)
query_channel_perf = """
WITH CustomerMetrics AS (
    SELECT 
        u.acquisition_channel,
        u.user_id,
        s.mrr_inr,
        s.active_months,
        (s.mrr_inr * s.active_months) AS realized_ltv,
        CASE WHEN s.status = 'Churned' THEN 1.0 ELSE 0.0 END AS is_churned
    FROM users u
    JOIN subscriptions s ON u.user_id = s.user_id
)
SELECT 
    acquisition_channel AS Channel,
    COUNT(user_id) AS Total_Customers,
    ROUND(AVG(is_churned) * 100, 1) AS Churn_Rate_Pct,
    ROUND(AVG(realized_ltv), 2) AS Avg_LTV_INR,
    ROUND(SUM(CASE WHEN is_churned = 0 THEN mrr_inr ELSE 0 END), 2) AS Current_Active_MRR
FROM CustomerMetrics
GROUP BY acquisition_channel
ORDER BY Avg_LTV_INR DESC;
"""

# Query B: Product Engagement vs. Churn Driver Analysis
query_engagement_churn = """
SELECT 
    CASE 
        WHEN f.weekly_logins <= 2 THEN '1. Low Usage (0-2 logins/wk)'
        WHEN f.weekly_logins <= 7 THEN '2. Moderate Usage (3-7 logins/wk)'
        ELSE '3. Power Users (8+ logins/wk)'
    END AS Engagement_Segment,
    COUNT(u.user_id) AS Users,
    ROUND(AVG(f.reports_exported), 1) AS Avg_Exports,
    ROUND(AVG(f.support_tickets), 1) AS Avg_Tickets,
    ROUND(AVG(CASE WHEN s.status = 'Churned' THEN 1.0 ELSE 0.0 END) * 100, 1) AS Churn_Rate_Pct
FROM users u
JOIN subscriptions s ON u.user_id = s.user_id
JOIN feature_usage f ON u.user_id = f.user_id
GROUP BY Engagement_Segment
ORDER BY Engagement_Segment;
"""

# Query C: Monthly Cohort Retention Summary
query_cohort = """
SELECT 
    u.signup_month AS Cohort_Month,
    COUNT(u.user_id) AS Cohort_Size,
    ROUND(AVG(s.active_months), 2) AS Avg_Retention_Months,
    ROUND(AVG(CASE WHEN s.status = 'Active' THEN 1.0 ELSE 0.0 END) * 100, 1) AS Still_Active_Pct,
    ROUND(SUM(s.mrr_inr * s.active_months), 2) AS Cohort_Total_Revenue
FROM users u
JOIN subscriptions s ON u.user_id = s.user_id
GROUP BY u.signup_month
ORDER BY u.signup_month;
"""

df_channel = pd.read_sql_query(query_channel_perf, conn)
df_engagement = pd.read_sql_query(query_engagement_churn, conn)
df_cohort = pd.read_sql_query(query_cohort, conn)
conn.close()

print("=== 1. ACQUISITION CHANNEL UNIT ECONOMICS (SQL CTE) ===")
print(df_channel.to_string(index=False))
print("\n=== 2. PRODUCT ENGAGEMENT VS. CHURN DRIVERS ===")
print(df_engagement.to_string(index=False))
print("\n=== 3. MONTHLY COHORT RETENTION PERFORMANCE ===")
print(df_cohort.to_string(index=False))

# ---------------------------------------------------------
# 4. EXPORT REPORTS & EXECUTIVE DASHBOARD VISUALIZATION
# ---------------------------------------------------------
df_channel.to_csv("channel_unit_economics.csv", index=False)
df_engagement.to_csv("engagement_churn_drivers.csv", index=False)
df_cohort.to_csv("monthly_cohort_retention.csv", index=False)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

# Chart 1: Churn Rate by Product Engagement Segment
axes[0].bar(
    ["Low Usage\n(0-2/wk)", "Moderate\n(3-7/wk)", "Power Users\n(8+/wk)"],
    df_engagement["Churn_Rate_Pct"],
    color=["#c0392b", "#f39c12", "#27ae60"],
    edgecolor="black"
)
axes[0].set_title("Churn Rate (%) by Weekly Product Usage")
axes[0].set_ylabel("Churn Rate (%)")
axes[0].set_ylim(0, 75)

# Chart 2: Average Customer LTV by Acquisition Channel
axes[1].bar(
    df_channel["Channel"],
    df_channel["Avg_LTV_INR"],
    color="#2980b9",
    edgecolor="black"
)
axes[1].set_title("Average Customer LTV (INR) by Channel")
axes[1].set_ylabel("Average LTV (INR)")
axes[1].tick_params(axis="x", rotation=15)

plt.tight_layout()
plt.savefig("saas_retention_dashboard.png", dpi=150)
print("\nGenerated SQLite DB, 3 CSV reports, and 'saas_retention_dashboard.png'.")