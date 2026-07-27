import sqlite3
import pandas as pd
import os
import re

def df_to_markdown_custom(df):
    headers = list(df.columns)
    markdown_lines = []
    # Header
    markdown_lines.append("| " + " | ".join(map(str, headers)) + " |")
    # Separator
    markdown_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    # Rows
    for _, row in df.iterrows():
        # Escape any pipe characters in values and convert to string
        row_str = [str(val).replace('|', '\\|').replace('\n', ' ') for val in row]
        markdown_lines.append("| " + " | ".join(row_str) + " |")
    return "\n".join(markdown_lines)

def run_queries(base_dir):
    db_path = os.path.join(base_dir, "rto_database.db")
    sql_path = os.path.join(base_dir, "sql_queries.sql")
    results_path = os.path.join(base_dir, "sql_query_results.md")
    
    if not os.path.exists(db_path):
        print(f"Error: Database not found at {db_path}")
        return
    if not os.path.exists(sql_path):
        print(f"Error: SQL file not found at {sql_path}")
        return
        
    conn = sqlite3.connect(db_path)
    
    # Read sql_queries.sql
    with open(sql_path, "r", encoding="utf-8") as f:
        sql_content = f.read()
        
    # Split queries by double-dash comments indicating query numbers
    # Each query starts with a comment like '-- Q1:' or '-- Q3A:'
    query_blocks = re.split(r"(-- Q\d+[A-Z_]*:[^\n]*)", sql_content)
    
    # The split results in [text_before, comment1, query1, comment2, query2, ...]
    queries = []
    start_idx = 1 if query_blocks[0].strip() == "" else 0
    
    i = start_idx
    while i < len(query_blocks):
        comment = query_blocks[i].strip()
        if i + 1 < len(query_blocks):
            sql = query_blocks[i+1].strip()
            queries.append((comment, sql))
            i += 2
        else:
            i += 1
            
    print(f"Found {len(queries)} SQL queries to run.")
    
    markdown_output = []
    markdown_output.append("# SQL Business Query Results\n")
    markdown_output.append("This document contains the output of the SQL business queries executed against the SQLite analytical database.\n")
    
    for idx, (comment, sql) in enumerate(queries, 1):
        # Extract title from comment
        title = comment.replace("--", "").strip()
        print(f"Running Query {idx}: {title}...")
        
        markdown_output.append(f"## {title}\n")
        markdown_output.append("### SQL Code\n")
        markdown_output.append(f"```sql\n{sql}\n```\n")
        
        try:
            # Run query with pandas
            df = pd.read_sql_query(sql, conn)
            
            markdown_output.append("### Query Results\n")
            if df.empty:
                markdown_output.append("*No data returned.*\n")
            else:
                markdown_output.append(df_to_markdown_custom(df) + "\n")
            markdown_output.append("\n---\n")
            
        except Exception as e:
            error_msg = f"Error executing query {idx}: {str(e)}"
            print(error_msg)
            markdown_output.append(f"**Execution Error:** `{str(e)}`\n\n---\n")
            
    conn.close()
    
    # Write to sql_query_results.md
    with open(results_path, "w", encoding="utf-8") as f:
        f.write("\n".join(markdown_output))
        
    print(f"All queries executed successfully. Results written to: {results_path}")

if __name__ == "__main__":
    base_path = os.path.dirname(os.path.abspath(__file__))
    run_queries(base_path)
