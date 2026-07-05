import pandas as pd
from sqlalchemy import create_engine

# Koneksi ke database source dan DWH
conn_str_source = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=sample;"
    "Trusted_Connection=yes;"
)

conn_str_dwh = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=DWH;"
    "Trusted_Connection=yes;"
)

engine_source = create_engine(f"mssql+pyodbc:///?odbc_connect={conn_str_source}")
engine_dwh    = create_engine(f"mssql+pyodbc:///?odbc_connect={conn_str_dwh}")

print("Koneksi berhasil!")

# ============================================
# ETL DimBranch
# ============================================
print("Loading DimBranch...")
df_branch = pd.read_sql("SELECT branch_id, branch_name, branch_location FROM branch", engine_source)
df_branch.columns = ['BranchID', 'BranchName', 'BranchLocation']
df_branch.to_sql('DimBranch', engine_dwh, if_exists='append', index=False)
print(f"DimBranch selesai! {len(df_branch)} baris dimuat.")

# ============================================
# ETL DimCustomer
# DimCustomer harus di-load SEBELUM DimAccount
# karena DimAccount FK ke DimCustomer
# ============================================
print("Loading DimCustomer...")
query_customer = """
    SELECT
        c.customer_id,
        c.customer_name,
        c.address,
        ci.city_name,
        s.state_name,
        c.age,
        c.gender,
        c.email
    FROM customer c
    JOIN city ci ON c.city_id = ci.city_id
    JOIN state s ON ci.state_id = s.state_id
"""
df_customer = pd.read_sql(query_customer, engine_source)
df_customer.columns = ['CustomerID', 'CustomerName', 'Address', 'CityName', 'StateName', 'Age', 'Gender', 'Email']

# UPPERCASE kolom tertentu (kecuali CustomerID, Age, Email)
df_customer['CustomerName'] = df_customer['CustomerName'].str.upper()
df_customer['Address']      = df_customer['Address'].str.upper()
df_customer['CityName']     = df_customer['CityName'].str.upper()
df_customer['StateName']    = df_customer['StateName'].str.upper()
df_customer['Gender']       = df_customer['Gender'].str.upper()

df_customer.to_sql('DimCustomer', engine_dwh, if_exists='append', index=False)
print(f"DimCustomer selesai! {len(df_customer)} baris dimuat.")

# ============================================
# ETL DimAccount
# Di-load SETELAH DimCustomer karena ada FK ke DimCustomer
# ============================================
print("Loading DimAccount...")
df_account = pd.read_sql("SELECT account_id, customer_id, account_type, balance, date_opened, status FROM account", engine_source)
df_account.columns = ['AccountID', 'CustomerID', 'AccountType', 'Balance', 'DateOpened', 'Status']
df_account.to_sql('DimAccount', engine_dwh, if_exists='append', index=False)
print(f"DimAccount selesai! {len(df_account)} baris dimuat.")

print("\n✅ Semua Dimension Table berhasil dimuat!")