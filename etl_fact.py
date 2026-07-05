import pandas as pd
import pyodbc
from sqlalchemy import create_engine

# Koneksi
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
# Sumber 1 — Dari SQL Server (transaction_db)
# ============================================
print("Membaca transaction_db...")
df_db = pd.read_sql("""
    SELECT 
        transaction_id, account_id, transaction_date,
        amount, transaction_type, branch_id
    FROM transaction_db
""", engine_source)

df_db.columns = ['TransactionID', 'AccountID', 'TransactionDate', 
                  'Amount', 'TransactionType', 'BranchID']

print(f"transaction_db: {len(df_db)} baris")

# ============================================
# Sumber 2 — Dari Excel
# ============================================
print("Membaca transaction_excel.xlsx...")
df_excel = pd.read_excel('data/transaction_excel.xlsx')

df_excel.columns = ['TransactionID', 'AccountID', 'TransactionDate',
                     'Amount', 'TransactionType', 'BranchID']

print(f"transaction_excel: {len(df_excel)} baris")

# ============================================
# Sumber 3 — Dari CSV
# ============================================
print("Membaca transaction_csv.csv...")
df_csv = pd.read_csv('data/transaction_csv.csv')

df_csv.columns = ['TransactionID', 'AccountID', 'TransactionDate',
                   'Amount', 'TransactionType', 'BranchID']

print(f"transaction_csv: {len(df_csv)} baris")

# ============================================
# Gabungkan 3 sumber & hapus duplikat
# ============================================
print("Menggabungkan data...")
df_all = pd.concat([df_db, df_excel, df_csv], ignore_index=True)
print(f"Total sebelum deduplikasi: {len(df_all)} baris")

# Hapus duplikat berdasarkan TransactionID
df_all = df_all.drop_duplicates(subset=['TransactionID'])
print(f"Total setelah deduplikasi: {len(df_all)} baris")

# Pastikan tipe data TransactionDate benar
df_all['TransactionDate'] = pd.to_datetime(df_all['TransactionDate'])

# ============================================
# Load ke FactTransaction
# ============================================
print("Loading ke FactTransaction...")
df_all.to_sql('FactTransaction', engine_dwh, if_exists='append', index=False)

print(f"\n✅ FactTransaction berhasil dimuat! {len(df_all)} baris total.")
