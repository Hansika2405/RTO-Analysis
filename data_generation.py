import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_data(output_dir):
    print(f"Starting data generation. Target directory: {output_dir}")
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Define Master Lists
    cities = [
        # Tier 1
        ("Mumbai", "Tier 1"), ("Delhi", "Tier 1"), ("Bengaluru", "Tier 1"), 
        ("Chennai", "Tier 1"), ("Hyderabad", "Tier 1"), ("Kolkata", "Tier 1"),
        # Tier 2
        ("Pune", "Tier 2"), ("Ahmedabad", "Tier 2"), ("Jaipur", "Tier 2"), 
        ("Lucknow", "Tier 2"), ("Kochi", "Tier 2"),
        # Tier 3
        ("Patna", "Tier 3"), ("Bhopal", "Tier 3"), ("Ranchi", "Tier 3"), 
        ("Guwahati", "Tier 3")
    ]
    
    categories = [
        "Apparel & Fashion", "Electronics", "Home Decor", "Beauty & Personal Care",
        "Footwear", "Toys & Baby Products", "Kitchenware", "Sports & Fitness"
    ]
    
    couriers = ["Expresscouriers", "SpeedyCargo", "SwiftShip", "RapidDelivery"]
    
    rto_reasons_list = [
        ("CUST_REFUSED", "Customer refused delivery"),
        ("UNREACHABLE", "Customer unreachable / Phone off"),
        ("ADDRESS_ISSUE", "Incorrect / Incomplete address"),
        ("DAMAGED", "Item damaged in transit"),
        ("WRONG_ITEM", "Wrong item shipped")
    ]
    
    # Define pincodes per city (say 5 pincodes per city)
    pincode_map = {}
    for city, tier in cities:
        prefix = "110" if city == "Delhi" else "400" if city == "Mumbai" else "560" if city == "Bengaluru" else "600" if city == "Chennai" else "500" if city == "Hyderabad" else "700" if city == "Kolkata" else "300"
        pincode_map[city] = [f"{prefix}{random.randint(100, 999)}" for _ in range(5)]

    # 2. Generate Customers
    num_customers = 5000
    customer_ids = list(range(10001, 10001 + num_customers))
    
    customer_data = []
    for cid in customer_ids:
        city_info = random.choice(cities)
        city, tier = city_info
        signup_date = datetime(2024, 7, 1) + timedelta(days=random.randint(0, 365))
        
        # Prior orders distribution (some are new, some are repeat)
        prior_orders = int(np.random.exponential(scale=3))
        
        # Prior RTO count
        prior_rto = 0
        if prior_orders > 0:
            # Baseline RTO rate for customer prior history
            prior_rto_prob = 0.15 if tier == "Tier 3" else 0.10
            # Elevate RTO for a subset of "serial returners" (risk memory)
            if random.random() < 0.10: 
                prior_rto_prob = 0.60
            
            prior_rto = sum(1 for _ in range(prior_orders) if random.random() < prior_rto_prob)
            
        customer_data.append({
            "customer_id": cid,
            "signup_date": signup_date.strftime("%Y-%m-%d"),
            "city": city,
            "city_tier": tier,
            "prior_orders_count": prior_orders,
            "prior_rto_count": prior_rto
        })
        
    df_customers = pd.DataFrame(customer_data)
    
    # 3. Generate Sellers
    num_sellers = 100
    seller_ids = list(range(2001, 2001 + num_sellers))
    
    seller_data = []
    for sid in seller_ids:
        category = random.choice(categories)
        onboarding_date = datetime(2023, 7, 1) + timedelta(days=random.randint(0, 500))
        # Inject some bad sellers with high RTO characteristics
        is_bad_seller = random.random() < 0.12
        seller_type = "bad" if is_bad_seller else "good"

        # Make seller rating consistent with seller quality
        if is_bad_seller:
            avg_rating = round(random.uniform(2.5, 3.8), 2)
        else:
            avg_rating = round(random.uniform(4.0, 4.9), 2)
        
        seller_data.append({
            "seller_id": sid,
            "category": category,
            "onboarding_date": onboarding_date.strftime("%Y-%m-%d"),
            "avg_rating": avg_rating,
            "seller_type": seller_type # internal tag for data gen
        })
        
    df_sellers = pd.DataFrame(seller_data)
    
    # 4. Generate Orders & Shipments
    # We will generate orders over a 12-month period: 2025-07-07 to 2026-07-06
    num_orders = 12000
    order_ids = list(range(50001, 50001 + num_orders))
    
    orders_data = []
    shipments_data = []
    rto_reasons_data = []
    
    start_date = datetime(2025, 7, 7)
    
    for i, oid in enumerate(order_ids):
        # Sample customer & seller
        cust = df_customers.sample(n=1).iloc[0]
        seller = df_sellers.sample(n=1).iloc[0]
        
        # Ensure order date is after customer signup and seller onboarding
        signup_dt = datetime.strptime(cust["signup_date"], "%Y-%m-%d")
        onboard_dt = datetime.strptime(seller["onboarding_date"], "%Y-%m-%d")
        min_dt = max(signup_dt, onboard_dt, start_date)
        
        days_range = (datetime(2026, 7, 6) - min_dt).days
        if days_range <= 0:
            order_date = datetime(2026, 7, 6) - timedelta(days=random.randint(0, 30))
        else:
            order_date = min_dt + timedelta(days=random.randint(0, days_range))
            
        # Category matches seller
        category = seller["category"]
        
        # Order Value distribution by category
        if category in ["Electronics"]:
            order_value = round(random.uniform(1500, 15000), 2)
        elif category in ["Apparel & Fashion", "Footwear", "Home Decor", "Sports & Fitness"]:
            order_value = round(random.uniform(400, 3000), 2)
        else: # Beauty, Toys, Kitchenware
            order_value = round(random.uniform(200, 1500), 2)
            
        # Pincode
        pincode = random.choice(pincode_map[cust["city"]])
        
        # Payment Mode - COD bias based on Customer Tier and Prior History
        cod_prob = 0.50
        if cust["city_tier"] == "Tier 3":
            cod_prob += 0.20
        elif cust["city_tier"] == "Tier 2":
            cod_prob += 0.10
            
        if cust["prior_orders_count"] == 0:
            cod_prob += 0.15 # new customers prefer COD
            
        cod_prob = min(0.90, max(0.20, cod_prob))
        payment_mode = "COD" if random.random() < cod_prob else "Prepaid"
        
        # Support tickets prior to delivery (mostly 0, but some have them, especially if COD/Tier3 or delayed)
        ticket_prob = 0.05
        if payment_mode == "COD": ticket_prob += 0.05
        if cust["city_tier"] == "Tier 3": ticket_prob += 0.03
        
        support_tickets = 0
        if random.random() < ticket_prob:
            support_tickets = random.choice([1, 2, 3])
            
        orders_data.append({
            "order_id": oid,
            "customer_id": cust["customer_id"],
            "seller_id": seller["seller_id"],
            "category": category,
            "order_date": order_date.strftime("%Y-%m-%d"),
            "order_value": order_value,
            "payment_mode": payment_mode,
            "pincode": pincode,
            "support_tickets_prior_to_delivery": support_tickets
        })
        
        # --- SHIPMENT GENERATION ---
        shipment_id = 70001 + i
        
        # Choose courier partner
        # We make Courier C slightly slower and SwiftShip slightly more premium/faster
        courier_partner = random.choice(couriers)
        
        dispatch_date = order_date + timedelta(days=random.randint(1, 2))
        
        # Promised delivery date
        transit_days_promised = 4
        if cust["city_tier"] == "Tier 2":
            transit_days_promised = 5
        elif cust["city_tier"] == "Tier 3":
            transit_days_promised = 7
            
        # SwiftShip has tighter SLA
        if courier_partner == "SwiftShip":
            transit_days_promised -= 1
            
        promised_delivery_date = dispatch_date + timedelta(days=transit_days_promised)
        
        # Status logic
        # 2% in-transit (only for recent orders in the last 5 days)
        # 3% cancelled before dispatch
        is_recent = (datetime(2026, 7, 6) - order_date).days <= 5
        
        if random.random() < 0.03:
            status = "Cancelled"
            actual_delivery_date = None
            reverse_logistics_cost = 0.0
        elif is_recent and random.random() < 0.50:
            status = "In-transit"
            actual_delivery_date = None
            reverse_logistics_cost = 0.0
        else:
            # Determine RTO probability with complex business correlations
           # Start with payment-method risk
            base_rto_prob = 0.03  # Prepaid baseline

            if payment_mode == "COD":
                base_rto_prob = 0.18  # COD is riskier, but not automatically extreme

            # City tier risk
            if cust["city_tier"] == "Tier 3":
                base_rto_prob += 0.06
            elif cust["city_tier"] == "Tier 2":
                base_rto_prob += 0.02

            # Customer's previous RTO behaviour
            if cust["prior_orders_count"] > 0:
                prior_rto_rate = cust["prior_rto_count"] / cust["prior_orders_count"]

                if prior_rto_rate > 0.40:
                    base_rto_prob += 0.18
                elif prior_rto_rate > 0.10:
                    base_rto_prob += 0.07
            else:
                base_rto_prob += 0.05  # First-order customer

            # Fashion and footwear are more refusal-prone
            if category in ["Apparel & Fashion", "Footwear"]:
                base_rto_prob += 0.06

            # Poor seller quality
            if seller["seller_type"] == "bad":
                base_rto_prob += 0.10

            # Courier risk
            if courier_partner == "RapidDelivery":
                base_rto_prob += 0.03

            # Customer contacted support before delivery
            if support_tickets > 0:
                base_rto_prob += 0.04 * support_tickets

            # Weekend dispatch
            is_weekend = dispatch_date.weekday() >= 5
            if is_weekend:
                base_rto_prob += 0.02
            
            # Simulate delay in transit
            delay_chance = 0.08

            if courier_partner == "RapidDelivery":
                delay_chance += 0.07

            if cust["city_tier"] == "Tier 3":
                delay_chance += 0.10

            # Start with no delay
            actual_transit_days = transit_days_promised

            # Decide whether this shipment is delayed
            if random.random() < delay_chance:
                delay_days = random.choice([2, 3, 5, 7])
                actual_transit_days += delay_days

                # Delay increases RTO risk more for COD orders
                if payment_mode == "COD":
                    base_rto_prob += 0.025 * delay_days

            # Keep final RTO probability between 1% and 80%
            base_rto_prob = min(0.80, max(0.01, base_rto_prob))

            # Final RTO decision
            if random.random() < base_rto_prob:
                status = "RTO"
                actual_delivery_date = None
                
                # Reverse logistics cost formula
                # Forward shipping fee + Reverse shipping fee + processing overhead
                forward_ship_fee = 45.0 if cust["city_tier"] == "Tier 1" else 65.0 if cust["city_tier"] == "Tier 2" else 85.0
                reverse_ship_fee = forward_ship_fee * 0.85 # reverse is slightly cheaper but still heavy
                overhead = 30.0 # packaging/restocking
                
                # Weight modifier by category
                weight_mod = 1.0
                if category in ["Electronics", "Home Decor", "Sports & Fitness"]:
                    weight_mod = 1.6
                
                reverse_logistics_cost = round((forward_ship_fee + reverse_ship_fee + overhead) * weight_mod, 2)
                
                # Generate RTO reason
                # Reason distribution depends on category/seller
                if seller["seller_type"] == "bad" and random.random() < 0.50:
                    reason = random.choice([("WRONG_ITEM", "Wrong item shipped"), ("DAMAGED", "Item damaged in transit")])
                elif category in ["Apparel & Fashion", "Footwear"] and random.random() < 0.40:
                    reason = ("CUST_REFUSED", "Customer refused delivery - Size/Fit issue")
                else:
                    reason = random.choice(rto_reasons_list)
                    
                rto_reasons_data.append({
                    "order_id": oid,
                    "reason_code": reason[0]
                })
            else:
                status = "Delivered"
                actual_delivery_date = dispatch_date + timedelta(days=actual_transit_days)
                reverse_logistics_cost = 0.0
                
        shipments_data.append({
            "shipment_id": shipment_id,
            "order_id": oid,
            "courier_partner": courier_partner,
            "dispatch_date": dispatch_date.strftime("%Y-%m-%d"),
            "promised_delivery_date": promised_delivery_date.strftime("%Y-%m-%d"),
            "actual_delivery_date": actual_delivery_date.strftime("%Y-%m-%d") if actual_delivery_date else None,
            "status": status,
            "reverse_logistics_cost": reverse_logistics_cost
        })

    df_orders = pd.DataFrame(orders_data)
    df_shipments = pd.DataFrame(shipments_data)
    df_rto_reasons = pd.DataFrame(rto_reasons_data)
    
    # 5. Generate City Interventions Table for Q20 (piloted in 3 cities starting Q1 2026)
    # Target Tier-3/Tier-2 high-RTO cities like Patna, Bhopal, and Lucknow for the pilot
    intervention_cities = ["Patna", "Bhopal", "Lucknow"]
    intervention_data = []
    for city, tier in cities:
        has_intervention = 1 if city in intervention_cities else 0
        pilot_start_date = "2026-01-01" if has_intervention else None
        intervention_data.append({
            "city": city,
            "has_intervention": has_intervention,
            "pilot_start_date": pilot_start_date
        })
    df_interventions = pd.DataFrame(intervention_data)
    
    # Apply synthetic improvement in pilot cities after Jan 1, 2026 (for Q20)
    # We will adjust actual RTO status for some orders in Patna/Bhopal/Lucknow after 2026-01-01
    # to show that the pilot intervention worked and reduced RTO.
    print("Simulating RTO reduction in intervention cities after pilot start date...")
    
    # Let's map cities
    orders_with_cities = df_orders.merge(df_customers[["customer_id", "city"]], on="customer_id")
    pilot_order_ids = orders_with_cities[orders_with_cities["city"].isin(intervention_cities) & orders_with_cities["order_date"].ge("2026-01-01")]["order_id"].tolist()
    
    # Convert ~25% of RTOs to Delivered in this subset to represent a successful intervention
    converted_count = 0
    for idx, row in df_shipments.iterrows():
        if row["order_id"] in pilot_order_ids and row["status"] == "RTO":
            # 25% chance to convert
            if random.random() < 0.25:
                df_shipments.at[idx, "status"] = "Delivered"
                # Remove from RTO reasons
                df_rto_reasons = df_rto_reasons[df_rto_reasons["order_id"] != row["order_id"]]
                # Set actual delivery date
                promised_dt = datetime.strptime(row["promised_delivery_date"], "%Y-%m-%d")
                df_shipments.at[idx, "actual_delivery_date"] = (promised_dt + timedelta(days=random.choice([-1, 0, 1]))).strftime("%Y-%m-%d")
                df_shipments.at[idx, "reverse_logistics_cost"] = 0.0
                converted_count += 1
                
    print(f"Successfully simulated pilot impact: converted {converted_count} RTO orders to Delivered in pilot cities.")
    
    # 6. Save DataFrames to CSV
    df_customers.to_csv(os.path.join(output_dir, "customers.csv"), index=False)
    df_sellers_save = df_sellers.drop(columns=["seller_type"])
    df_sellers_save.to_csv(os.path.join(output_dir, "sellers.csv"), index=False)
    df_orders.to_csv(os.path.join(output_dir, "orders.csv"), index=False)
    df_shipments.to_csv(os.path.join(output_dir, "shipments.csv"), index=False)
    df_rto_reasons.to_csv(os.path.join(output_dir, "rto_reasons.csv"), index=False)
    df_interventions.to_csv(os.path.join(output_dir, "city_interventions.csv"), index=False)
    
    print("CSV data generation complete.")
    
    # Print some quick statistics
    shipped_count = len(df_shipments[df_shipments["status"] != "Cancelled"])
    rto_count = len(df_shipments[df_shipments["status"] == "RTO"])
    overall_rto_rate = (rto_count / shipped_count) * 100
    print(f"Total Shipped Orders: {shipped_count}")
    print(f"Total RTO Orders: {rto_count}")
    print(f"Overall RTO Rate: {overall_rto_rate:.2f}%")

if __name__ == "__main__":
    out_path = os.path.dirname(os.path.abspath(__file__))
    generate_data(out_path)
