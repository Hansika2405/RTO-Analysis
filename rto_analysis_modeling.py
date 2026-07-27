import sqlite3
import pandas as pd
import numpy as np
import json
import os
from scipy import stats
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, precision_recall_curve, auc, roc_curve
from sklearn.preprocessing import StandardScaler

def run_analysis_and_modeling(base_dir):
    db_path = os.path.join(base_dir, "rto_database.db")
    if not os.path.exists(db_path):
        print(f"Error: Database not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    
    # 1. Ingest Data for Python
    query = "SELECT * FROM order_analysis_view"
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    print(f"Loaded {len(df)} records from order_analysis_view for modeling.")
    
    # Clean data: drop Cancelled and In-transit orders for modeling (since RTO outcome is unknown/unrealized)
    df_model = df[df["status"].isin(["Delivered", "RTO"])].copy()
    print(f"Filtered to {len(df_model)} completed orders (Delivered/RTO) for statistical analysis and modeling.")
    
    # Create target variable: 1 if RTO, 0 if Delivered
    df_model["is_rto"] = (df_model["status"] == "RTO").astype(int)
    
    # Define features
    # is_new_customer
    df_model["is_new_customer"] = (df_model["customer_prior_orders_count"] == 0).astype(int)
    
    # customer_prior_rto_rate
    df_model["customer_prior_rto_rate"] = df_model.apply(
        lambda r: r["customer_prior_rto_count"] / r["customer_prior_orders_count"] 
        if r["customer_prior_orders_count"] > 0 else 0.0, axis=1
    )
    
    # seller RTO rate and Z-score vs category peers
    # First, calculate category stats
    cat_stats = df_model.groupby("category")["is_rto"].agg(["mean", "std"]).reset_index()
    cat_stats.columns = ["category", "cat_mean", "cat_std"]
    # Replace standard deviation of 0 with small value to avoid division by zero
    cat_stats["cat_std"] = cat_stats["cat_std"].replace(0, 0.01)
    
    # Seller RTO stats
    seller_stats = df_model.groupby(["seller_id", "category"])["is_rto"].agg(["mean", "count"]).reset_index()
    seller_stats.columns = ["seller_id", "category", "seller_mean", "seller_count"]
    
    # Merge
    seller_stats = seller_stats.merge(cat_stats, on="category")
    seller_stats["seller_rto_zscore"] = (seller_stats["seller_mean"] - seller_stats["cat_mean"]) / seller_stats["cat_std"]
    
    # For sellers with very low volume, shrink their Z-score to 0 to avoid noise
    seller_stats.loc[seller_stats["seller_count"] < 5, "seller_rto_zscore"] = 0.0
    
    df_model = df_model.merge(seller_stats[["seller_id", "seller_rto_zscore"]], on="seller_id", how="left")
    df_model["seller_rto_zscore"] = df_model["seller_rto_zscore"].fillna(0.0)
    
    # order_value_bucket
    df_model["is_low_value"] = (df_model["order_value"] < 500).astype(int)
    df_model["is_high_value"] = (df_model["order_value"] > 1500).astype(int)
    
    # Dispatch weekend
    df_model["dispatch_day"] = pd.to_datetime(df_model["dispatch_date"]).dt.weekday
    df_model["is_weekend_dispatch"] = df_model["dispatch_day"].isin([5, 6]).astype(int)
    
    # Support tickets prior to delivery
    # (Since this is available pre-delivery, we include it)
    
    # ----------------------------------------------------
    # 2. STATISTICAL ANALYSIS
    # ----------------------------------------------------
    stats_results = {}
    
    # Test A: Two-proportion z-test (COD vs Prepaid RTO rate)
    cod_orders = df_model[df_model["payment_mode"] == "COD"]
    prepaid_orders = df_model[df_model["payment_mode"] == "Prepaid"]
    
    n_cod = len(cod_orders)
    x_cod = cod_orders["is_rto"].sum()
    p_cod = x_cod / n_cod if n_cod > 0 else 0
    
    n_prepaid = len(prepaid_orders)
    x_prepaid = prepaid_orders["is_rto"].sum()
    p_prepaid = x_prepaid / n_prepaid if n_prepaid > 0 else 0
    
    # Pooled proportion
    p_pool = (x_cod + x_prepaid) / (n_cod + n_prepaid)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1/n_cod + 1/n_prepaid))
    z_stat = (p_cod - p_prepaid) / se_pool
    p_val_z = 2 * (1 - stats.norm.cdf(abs(z_stat)))
    
    stats_results["z_test_cod_prepaid"] = {
        "cod_shipped": int(n_cod),
        "cod_rto": int(x_cod),
        "cod_rto_rate": float(p_cod),
        "prepaid_shipped": int(n_prepaid),
        "prepaid_rto": int(x_prepaid),
        "prepaid_rto_rate": float(p_prepaid),
        "z_statistic": float(z_stat),
        "p_value": float(p_val_z),
        "significant": bool(p_val_z < 0.05)
    }
    
    # Test B: Chi-Square Test of Independence (RTO vs Category)
    contingency_cat = pd.crosstab(df_model["category"], df_model["is_rto"])
    chi2_cat, p_val_cat, _, _ = stats.chi2_contingency(contingency_cat)
    stats_results["chisq_category"] = {
        "chi2_stat": float(chi2_cat),
        "p_value": float(p_val_cat),
        "significant": bool(p_val_cat < 0.05)
    }
    
    # Test C: Chi-Square Test of Independence (RTO vs City Tier)
    contingency_tier = pd.crosstab(df_model["city_tier"], df_model["is_rto"])
    chi2_tier, p_val_tier, _, _ = stats.chi2_contingency(contingency_tier)
    stats_results["chisq_city_tier"] = {
        "chi2_stat": float(chi2_tier),
        "p_value": float(p_val_tier),
        "significant": bool(p_val_tier < 0.05)
    }
    
    print("Statistical tests completed.")
    
    # ----------------------------------------------------
    # 3. MACHINE LEARNING MODELING
    # ----------------------------------------------------
    # We will build a pre-dispatch model.
    # Features available pre-dispatch:
    # - payment_mode (COD vs Prepaid)
    # - city_tier (one-hot)
    # - is_new_customer
    # - customer_prior_rto_rate
    # - order_value
    # - category (one-hot)
    # - seller_rto_zscore
    
    features_to_use = [
        "payment_mode", "city_tier", "is_new_customer", 
        "customer_prior_rto_rate", "order_value", "category", "seller_rto_zscore"
    ]
    
    X = df_model[features_to_use].copy()
    y = df_model["is_rto"].copy()
    
    # One-hot encoding
    X = pd.get_dummies(X, columns=["payment_mode", "city_tier", "category"], drop_first=True)
    
    # Convert booleans to ints
    for col in X.columns:
        if X[col].dtype == bool:
            X[col] = X[col].astype(int)
            
    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
    
    # Scale numeric columns: order_value, customer_prior_rto_rate, seller_rto_zscore
    scaler = StandardScaler()
    scale_cols = ["order_value", "customer_prior_rto_rate", "seller_rto_zscore"]
    X_train_scaled = X_train.copy()
    X_test_scaled = X_test.copy()
    
    X_train_scaled[scale_cols] = scaler.fit_transform(X_train[scale_cols])
    X_test_scaled[scale_cols] = scaler.transform(X_test[scale_cols])
    
    # Model A: Logistic Regression (Interpretable)
    lr_model = LogisticRegression(max_iter=1000, random_state=42)
    lr_model.fit(X_train_scaled, y_train)
    
    y_pred_prob_lr = lr_model.predict_proba(X_test_scaled)[:, 1]
    auc_lr = roc_auc_score(y_test, y_pred_prob_lr)
    
    # Coefficients for explanation
    coefficients = pd.DataFrame({
        "Feature": X_train.columns,
        "Coefficient": lr_model.coef_[0]
    }).sort_values(by="Coefficient", ascending=False)
    
    # Model B: Random Forest (Benchmark)
    rf_model = RandomForestClassifier(n_estimators=150, max_depth=8, random_state=42)
    rf_model.fit(X_train, y_train) # Random forest doesn't strictly need scaling
    
    y_pred_prob_rf = rf_model.predict_proba(X_test)[:, 1]
    auc_rf = roc_auc_score(y_test, y_pred_prob_rf)
    
    # Feature importances
    importances = pd.DataFrame({
        "Feature": X_train.columns,
        "Importance": rf_model.feature_importances_
    }).sort_values(by="Importance", ascending=False)
    
    print(f"Logistic Regression AUC: {auc_lr:.4f}")
    print(f"Random Forest AUC: {auc_rf:.4f}")
    
    # Curves for Dashboard
    # ROC curve points
    fpr, tpr, _ = roc_curve(y_test, y_pred_prob_lr)
    roc_data = [{"fpr": float(f), "tpr": float(t)} for f, t in zip(fpr[::10], tpr[::10])] # subsample for size
    
    # PR curve points
    precision, recall, _ = precision_recall_curve(y_test, y_pred_prob_lr)
    pr_auc = auc(recall, precision)
    pr_data = [{"recall": float(r), "precision": float(p)} for r, p in zip(recall[::10], precision[::10])]
    
    # ----------------------------------------------------
    # 4. BUSINESS SIMULATION (Prepaid Nudge Slider)
    # ----------------------------------------------------
    # Focus interventions on COD orders.
    # Predict RTO probability on the entire COD subset.
    # Filter X to only COD orders
    X_cod_full = X[X["payment_mode_Prepaid"] == 0].copy()
    df_cod_full = df_model[df_model["payment_mode"] == "COD"].copy()
    
    # Predict probability using LR
    # Scale features
    X_cod_scaled = X_cod_full.copy()
    X_cod_scaled[scale_cols] = scaler.transform(X_cod_full[scale_cols])
    
    df_cod_full["rto_prob"] = lr_model.predict_proba(X_cod_scaled)[:, 1]
    
    # Run the what-if threshold simulation
    # Let's say:
    # - If P(RTO) > threshold, we require Prepaid (or partial payment).
    # - Conversion rate of COD users forced to prepaid: 45% (convert and pay).
    # - Drop-off rate (loss): 55% (refuse to order, volume lost).
    # - For those who convert (45%), their RTO rate drops to the Prepaid baseline (which is ~8%).
    # - Contribution margin is 18% of order value.
    # - Cost per RTO order = forward shipping + reverse shipping + overhead (stored in df_cod_full['reverse_logistics_cost'])
    #   If they don't RTO, reverse cost is 0.
    
    simulation_curve = []
    
    # Baseline: no intervention (equivalent to threshold = 1.0)
    baseline_cod_gov = df_cod_full["order_value"].sum()
    baseline_cod_delivered_gov = df_cod_full[df_cod_full["is_rto"] == 0]["order_value"].sum()
    baseline_cod_rto_cost = df_cod_full["reverse_logistics_cost"].sum()
    baseline_contribution = baseline_cod_delivered_gov * 0.18 - baseline_cod_rto_cost
    
    # Add prepaid baseline numbers
    df_prepaid = df_model[df_model["payment_mode"] == "Prepaid"]
    prepaid_gov = df_prepaid["order_value"].sum()
    prepaid_delivered = df_prepaid[df_prepaid["is_rto"] == 0]["order_value"].sum()
    prepaid_rto_cost = df_prepaid["reverse_logistics_cost"].sum()
    
    total_baseline_gov = baseline_cod_gov + prepaid_gov
    total_baseline_net_rev = baseline_cod_delivered_gov + prepaid_delivered
    total_baseline_rto_cost = baseline_cod_rto_cost + prepaid_rto_cost
    total_baseline_profit = total_baseline_net_rev * 0.18 - total_baseline_rto_cost
    
    # Iterate threshold from 0.05 to 1.00 (in 0.05 increments)
    for threshold in np.linspace(0.0, 1.0, 21):
        threshold = round(float(threshold), 2)
        
        # Split COD orders into High Risk (flagged) and Low Risk (allowed COD)
        high_risk = df_cod_full[df_cod_full["rto_prob"] >= threshold]
        low_risk = df_cod_full[df_cod_full["rto_prob"] < threshold]
        
        # Low risk orders proceed as COD (normal conversion, normal RTO)
        low_risk_gov = low_risk["order_value"].sum()
        low_risk_delivered_gov = low_risk[low_risk["is_rto"] == 0]["order_value"].sum()
        low_risk_rto_cost = low_risk["reverse_logistics_cost"].sum()
        low_risk_rto_count = low_risk["is_rto"].sum()
        
        # High risk orders are forced to Prepaid:
        # 45% convert to Prepaid
        # 55% drop off
        num_high_risk = len(high_risk)
        high_risk_original_gov = high_risk["order_value"].sum()
        
        converted_gov = high_risk_original_gov * 0.45
        dropped_gov = high_risk_original_gov * 0.55
        
        # For the converted orders (45% of high risk):
        # RTO rate drops to prepaid average (~8%)
        converted_rto_rate = 0.08
        converted_delivered_gov = converted_gov * (1 - converted_rto_rate)
        
        # Reverse cost for RTO orders in converted segment
        # Average reverse cost per RTO order in high risk segment
        avg_rev_cost = high_risk["reverse_logistics_cost"].mean() if len(high_risk) > 0 else 120.0
        if np.isnan(avg_rev_cost): avg_rev_cost = 120.0
        
        # Number of RTOs in converted segment
        converted_count = num_high_risk * 0.45
        converted_rto_count = converted_count * converted_rto_rate
        converted_rto_cost = converted_rto_count * avg_rev_cost
        
        # Combine low risk + converted prepaid + baseline prepaid
        sim_gov = low_risk_gov + converted_gov + prepaid_gov
        sim_net_rev = low_risk_delivered_gov + converted_delivered_gov + prepaid_delivered
        sim_rto_cost = low_risk_rto_cost + converted_rto_cost + prepaid_rto_cost
        sim_profit = sim_net_rev * 0.18 - sim_rto_cost
        
        gov_loss_pct = ((total_baseline_gov - sim_gov) / total_baseline_gov) * 100
        rto_saved_pct = ((total_baseline_rto_cost - sim_rto_cost) / total_baseline_rto_cost) * 100
        profit_delta = sim_profit - total_baseline_profit
        
        # Estimate overall RTO rate under this threshold
        total_rto_count_sim = low_risk_rto_count + converted_rto_count + (df_prepaid["is_rto"].sum())
        total_shipped_sim = len(low_risk) + converted_count + len(df_prepaid)
        sim_rto_rate = (total_rto_count_sim / total_shipped_sim * 100) if total_shipped_sim > 0 else 0.0
        
        simulation_curve.append({
            "threshold": threshold,
            "flagged_orders_pct": float(len(high_risk) / len(df_cod_full) * 100),
            "gov": float(sim_gov),
            "net_revenue": float(sim_net_rev),
            "rto_cost": float(sim_rto_cost),
            "profit": float(sim_profit),
            "profit_delta": float(profit_delta),
            "gov_loss_pct": float(gov_loss_pct),
            "rto_saved_pct": float(rto_saved_pct),
            "rto_rate_pct": float(sim_rto_rate)
        })
        
    print("Business simulation completed.")
    
    # ----------------------------------------------------
    # 5. PACKAGING AND SAVING DATA FOR DASHBOARD
    # ----------------------------------------------------
    # Prepare aggregation metrics
    
    # Monthly RTO Trend
    monthly_stats = df_model.groupby(df_model["order_date"].str[:7])["is_rto"].agg(["count", "sum"]).reset_index()
    monthly_stats.columns = ["month", "shipped", "rto"]
    monthly_stats["rto_rate"] = (monthly_stats["rto"] / monthly_stats["shipped"] * 100).round(2)
    # Calculate rolling 3m average
    monthly_stats["rolling_avg"] = monthly_stats["rto_rate"].rolling(window=3, min_periods=1).mean().round(2)
    monthly_list = monthly_stats.to_dict(orient="records")
    
    # Geographic RTO
    geo_stats = df_model.groupby(["customer_city", "city_tier"])["is_rto"].agg(["count", "sum"]).reset_index()
    geo_stats.columns = ["city", "tier", "shipped", "rto"]
    geo_stats["rto_rate"] = (geo_stats["rto"] / geo_stats["shipped"] * 100).round(2)
    
    # Geographic Cost
    geo_cost = df_model.groupby("customer_city")["reverse_logistics_cost"].sum().reset_index()
    geo_stats = geo_stats.merge(geo_cost, left_on="city", right_on="customer_city").drop(columns=["customer_city"])
    geo_stats.columns = ["city", "tier", "shipped", "rto", "rto_rate", "reverse_cost"]
    geo_list = geo_stats.to_dict(orient="records")
    
    # Category RTO
    cat_summary = df_model.groupby("category").agg(
        shipped=("is_rto", "count"),
        rto=("is_rto", "sum"),
        reverse_cost=("reverse_logistics_cost", "sum")
    ).reset_index()
    cat_summary["rto_rate"] = (cat_summary["rto"] / cat_summary["shipped"] * 100).round(2)
    cat_list = cat_summary.to_dict(orient="records")
    
    # Seller Outliers (Top 10 highest Z-score sellers)
    seller_outliers = df_model.groupby(["seller_id", "category", "seller_rating"]).agg(
        shipped=("is_rto", "count"),
        rto=("is_rto", "sum")
    ).reset_index()
    seller_outliers["rto_rate"] = (seller_outliers["rto"] / seller_outliers["shipped"] * 100).round(2)
    seller_outliers = seller_outliers.merge(seller_stats[["seller_id", "seller_rto_zscore"]].drop_duplicates(), on="seller_id")
    seller_outliers = seller_outliers[seller_outliers["shipped"] >= 15].sort_values(by="seller_rto_zscore", ascending=False).head(10)
    seller_list = seller_outliers.to_dict(orient="records")
    
    # Customer Segments (First-order vs Repeat)
    df_model["prior_orders_bin"] = df_model["customer_prior_orders_count"].apply(
        lambda x: "New (0)" if x == 0 else "Repeat (1-2)" if x <= 2 else "Tenured (3+)"
    )
    cust_segment = df_model.groupby("prior_orders_bin")["is_rto"].agg(["count", "sum"]).reset_index()
    cust_segment.columns = ["segment", "shipped", "rto"]
    cust_segment["rto_rate"] = (cust_segment["rto"] / cust_segment["shipped"] * 100).round(2)
    cust_list = cust_segment.to_dict(orient="records")
    
    # Repeat RTO Cohorts (Risk Memory)
    df_model["prior_rto_bin"] = df_model["customer_prior_rto_count"].apply(
        lambda x: "0 Prior RTOs" if x == 0 else "1 Prior RTO" if x == 1 else "2+ Prior RTOs"
    )
    rto_memory = df_model.groupby("prior_rto_bin")["is_rto"].agg(["count", "sum"]).reset_index()
    rto_memory.columns = ["cohort", "shipped", "rto"]
    rto_memory["rto_rate"] = (rto_memory["rto"] / rto_memory["shipped"] * 100).round(2)
    memory_list = rto_memory.to_dict(orient="records")
    
    # Executive Summary Cards
    shipped_total = int(df_model["is_rto"].count())
    rto_total = int(df_model["is_rto"].sum())
    overall_rto_rate = float(rto_total / shipped_total * 100)
    total_rev_cost = float(df_model["reverse_logistics_cost"].sum())
    cost_per_rto = float(total_rev_cost / rto_total) if rto_total > 0 else 0.0
    gross_volume = float(df_model["order_value"].sum())
    net_revenue = float(df_model[df_model["is_rto"] == 0]["order_value"].sum())
    
    # Model coefficients dict
    coef_dict = coefficients.to_dict(orient="records")
    
    # Final package
    dashboard_data = {
        "summary": {
            "shipped_orders": shipped_total,
            "rto_orders": rto_total,
            "rto_rate_pct": round(overall_rto_rate, 2),
            "total_reverse_cost": round(total_rev_cost, 2),
            "cost_per_rto": round(cost_per_rto, 2),
            "gross_order_value": round(gross_volume, 2),
            "net_revenue": round(net_revenue, 2),
            "baseline_profit": round(total_baseline_profit, 2)
        },
        "stats_tests": stats_results,
        "monthly_trend": monthly_list,
        "geography": geo_list,
        "category": cat_list,
        "sellers": seller_list,
        "customer_segments": cust_list,
        "risk_memory": memory_list,
        "model_performance": {
            "auc_lr": float(auc_lr),
            "auc_rf": float(auc_rf),
            "pr_auc": float(pr_auc),
            "roc_curve": roc_data,
            "pr_curve": pr_data,
            "coefficients": coef_dict
        },
        "simulation": simulation_curve
    }
    
    # Write to file
    out_json_path = os.path.join(base_dir, "dashboard_data.json")
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(dashboard_data, f, indent=4)
        
    # Write to dashboard/data.js (bypasses CORS restrictions on direct file:// openings)
    dashboard_dir = os.path.join(base_dir, "dashboard")
    os.makedirs(dashboard_dir, exist_ok=True)
    out_js_path = os.path.join(dashboard_dir, "data.js")
    with open(out_js_path, "w", encoding="utf-8") as f:
        f.write("const DASHBOARD_DATA = ")
        json.dump(dashboard_data, f, indent=4)
        f.write(";")
        
    print(f"Analysis and modeling complete. Dashboard data written to: {out_json_path} and {out_js_path}")

if __name__ == "__main__":
    base_path = os.path.dirname(os.path.abspath(__file__))
    run_analysis_and_modeling(base_path)
