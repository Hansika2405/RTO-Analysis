import sqlite3
import pandas as pd
import os

def setup_database(base_dir):
    db_path = os.path.join(base_dir, "rto_database.db")
    print(f"Setting up SQLite database at: {db_path}")
    
    # Remove existing db if any
    if os.path.exists(db_path):
        os.remove(db_path)
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 1. Create Transactional Tables
    cursor.execute("""
    CREATE TABLE customers (
        customer_id INT PRIMARY KEY,
        signup_date DATE,
        city VARCHAR(100),
        city_tier VARCHAR(20),
        prior_orders_count INT,
        prior_rto_count INT
    )
    """)
    
    cursor.execute("""
    CREATE TABLE sellers (
        seller_id INT PRIMARY KEY,
        category VARCHAR(100),
        onboarding_date DATE,
        avg_rating DECIMAL(3,2)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE orders (
        order_id INT PRIMARY KEY,
        customer_id INT,
        seller_id INT,
        category VARCHAR(100),
        order_date DATE,
        order_value DECIMAL(10,2),
        payment_mode VARCHAR(20),
        pincode VARCHAR(20),
        support_tickets_prior_to_delivery INT,
        FOREIGN KEY(customer_id) REFERENCES customers(customer_id),
        FOREIGN KEY(seller_id) REFERENCES sellers(seller_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE shipments (
        shipment_id INT PRIMARY KEY,
        order_id INT,
        courier_partner VARCHAR(100),
        dispatch_date DATE,
        promised_delivery_date DATE,
        actual_delivery_date DATE,
        status VARCHAR(50),
        reverse_logistics_cost DECIMAL(10,2),
        FOREIGN KEY(order_id) REFERENCES orders(order_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE rto_reasons (
        order_id INT,
        reason_code VARCHAR(100),
        FOREIGN KEY(order_id) REFERENCES orders(order_id)
    )
    """)
    
    cursor.execute("""
    CREATE TABLE city_interventions (
        city VARCHAR(100) PRIMARY KEY,
        has_intervention INT,
        pilot_start_date DATE
    )
    """)
    
    print("Database tables created.")
    conn.commit()
    
    # 2. Ingest CSV Data
    tables = ["customers", "sellers", "orders", "shipments", "rto_reasons", "city_interventions"]
    for table in tables:
        csv_file = os.path.join(base_dir, f"{table}.csv")
        if os.path.exists(csv_file):
            print(f"Loading {csv_file} into table '{table}'...")
            df = pd.read_csv(csv_file)
            
            # Use pandas to write to SQLite
            df.to_sql(table, conn, if_exists="append", index=False)
        else:
            print(f"Warning: {csv_file} not found!")
            
    print("CSV ingestion complete.")
    conn.commit()
    
    # 3. Create Materialized Analytical View (as a VIEW or TABLE for performance)
    print("Creating order_analysis_view...")
    cursor.execute("DROP VIEW IF EXISTS order_analysis_view")
    
    # We will create a Table instead of a View to act as a "Materialized View" representing DB analytical pipelines
    cursor.execute("""
    CREATE TABLE order_analysis_view AS
    SELECT 
        o.order_id,
        o.customer_id,
        o.seller_id,
        o.category,
        o.order_date,
        o.order_value,
        o.payment_mode,
        o.pincode,
        o.support_tickets_prior_to_delivery,
        
        s.courier_partner,
        s.dispatch_date,
        s.promised_delivery_date,
        s.actual_delivery_date,
        s.status,
        s.reverse_logistics_cost,
        
        c.city AS customer_city,
        c.city_tier,
        c.prior_orders_count AS customer_prior_orders_count,
        c.prior_rto_count AS customer_prior_rto_count,
        
        sel.avg_rating AS seller_rating,
        sel.onboarding_date AS seller_onboarding_date,
        
        r.reason_code AS rto_reason_code,
        
        i.has_intervention,
        i.pilot_start_date
    FROM orders o
    LEFT JOIN shipments s ON o.order_id = s.order_id
    LEFT JOIN customers c ON o.customer_id = c.customer_id
    LEFT JOIN sellers sel ON o.seller_id = sel.seller_id
    LEFT JOIN rto_reasons r ON o.order_id = r.order_id
    LEFT JOIN city_interventions i ON c.city = i.city
    """)
    
    conn.commit()
    print("Analytical view 'order_analysis_view' materialized successfully.")
    
    # Verify view count
    cursor.execute("SELECT COUNT(*) FROM order_analysis_view")
    count = cursor.fetchone()[0]
    print(f"Total rows in order_analysis_view: {count}")
    
    conn.close()
    print("Database setup complete.")

if __name__ == "__main__":
    base_path = os.path.dirname(os.path.abspath(__file__))
    setup_database(base_path)
