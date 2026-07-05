# Membangun Data Pipeline Perbankan: ETL dari berbagai sumber ke Data Warehouse

**Program:** Virtual Internship Experience (VIX) - ID/X Partners x Rakamin Academy  
**Role:** Data Engineer  
**Author:** Muhamad Reza Al Ramadhan  

---

## 📋 Deskripsi Project

Salah satu client perbankan ID/X Partners kesulitan mengekstrak data dari berbagai sumber (Excel, CSV, SQL Server) secara bersamaan sehingga pelaporan dan analisis mengalami keterlambatan.

Sebagai Data Engineer, tugas utama adalah:
1. Membangun **Data Warehouse (DWH)** di SQL Server
2. Membuat **ETL pipeline** otomatis menggunakan Python
3. Membuat **Stored Procedure** untuk memudahkan pelaporan

---

## 🗂️ Sumber Data

| No | Sumber | Tipe |
|----|--------|------|
| 1 | transaction_excel | File Excel (.xlsx) |
| 2 | transaction_csv | File CSV (.csv) |
| 3 | transaction_db | Database SQL Server |
| 4 | account | Database SQL Server |
| 5 | customer | Database SQL Server |
| 6 | branch | Database SQL Server |
| 7 | city | Database SQL Server |
| 8 | state | Database SQL Server |

---

## 🏗️ Task 1: Membuat Data Warehouse

Database baru bernama **DWH** dibuat di SQL Server dengan 4 tabel menggunakan **Snowflake Schema**.

### Mengapa Snowflake Schema?

Struktur DWH ini menggunakan Snowflake Schema karena DimCustomer tidak langsung terhubung ke FactTransaction, melainkan melalui DimAccount. Ini masuk akal untuk kasus perbankan karena:
- Satu customer bisa punya **banyak account**
- Memisahkan DimCustomer dan DimAccount menghindari duplikasi data customer
- Lebih mudah di-maintain kalau ada perubahan data customer

### Schema

```
DimCustomer
     ↑
CustomerID (FK)
     │
DimAccount ──── AccountID (FK) ──── FactTransaction ──── BranchID (FK) ──── DimBranch
```

### DDL Script

```sql
CREATE DATABASE DWH;
USE DWH;

-- Tabel DimBranch
CREATE TABLE DimBranch (
    BranchID        INT PRIMARY KEY,
    BranchName      VARCHAR(100),
    BranchLocation  VARCHAR(255)
);

-- Tabel DimCustomer
CREATE TABLE DimCustomer (
    CustomerID      INT PRIMARY KEY,
    CustomerName    VARCHAR(100),
    Address         VARCHAR(255),
    CityName        VARCHAR(100),
    StateName       VARCHAR(100),
    Age             INT,
    Gender          VARCHAR(20),
    Email           VARCHAR(100)
);

-- Tabel DimAccount
-- CustomerID di sini FK ke DimCustomer (Snowflake Schema)
CREATE TABLE DimAccount (
    AccountID       INT PRIMARY KEY,
    CustomerID      INT,
    AccountType     VARCHAR(50),
    Balance         DECIMAL(18,2),
    DateOpened      DATE,
    Status          VARCHAR(20),
    FOREIGN KEY (CustomerID) REFERENCES DimCustomer(CustomerID)
);

-- Tabel FactTransaction
CREATE TABLE FactTransaction (
    TransactionID   INT PRIMARY KEY,
    AccountID       INT,
    TransactionDate DATETIME,
    Amount          DECIMAL(18,2),
    TransactionType VARCHAR(50),
    BranchID        INT,
    FOREIGN KEY (AccountID) REFERENCES DimAccount(AccountID),
    FOREIGN KEY (BranchID)  REFERENCES DimBranch(BranchID)
);
```

> **Catatan:** Urutan pembuatan tabel penting — DimCustomer harus dibuat sebelum DimAccount karena DimAccount mereferensikan DimCustomer via Foreign Key.

---

## ⚙️ Task 2: ETL Dimension Tables

Karena Talend Open Studio sudah resmi dipensiunkan (retired) sejak Januari 2024, ETL dikerjakan menggunakan **Python** dengan library `pandas`, `pyodbc`, dan `sqlalchemy`.

### Prerequisites

```bash
pip install pandas pyodbc sqlalchemy openpyxl
```

### `etl_dimension.py`

```python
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
```

> **Catatan:** Urutan loading penting — DimCustomer harus di-load sebelum DimAccount karena ada Foreign Key constraint.

---

## ⚙️ Task 3: ETL FactTransaction

Menggabungkan 3 sumber data berbeda dan memastikan tidak ada duplikat.

### `etl_fact.py`

```python
import pandas as pd
from sqlalchemy import create_engine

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

# Sumber 1 — SQL Server
print("Membaca transaction_db...")
df_db = pd.read_sql("""
    SELECT transaction_id, account_id, transaction_date,
           amount, transaction_type, branch_id
    FROM transaction_db
""", engine_source)
df_db.columns = ['TransactionID', 'AccountID', 'TransactionDate',
                  'Amount', 'TransactionType', 'BranchID']
print(f"transaction_db: {len(df_db)} baris")

# Sumber 2 — Excel
print("Membaca transaction_excel.xlsx...")
df_excel = pd.read_excel('data/transaction_excel.xlsx')
df_excel.columns = ['TransactionID', 'AccountID', 'TransactionDate',
                     'Amount', 'TransactionType', 'BranchID']
print(f"transaction_excel: {len(df_excel)} baris")

# Sumber 3 — CSV
print("Membaca transaction_csv.csv...")
df_csv = pd.read_csv('data/transaction_csv.csv')
df_csv.columns = ['TransactionID', 'AccountID', 'TransactionDate',
                   'Amount', 'TransactionType', 'BranchID']
print(f"transaction_csv: {len(df_csv)} baris")

# Gabungkan & deduplikasi
print("Menggabungkan data...")
df_all = pd.concat([df_db, df_excel, df_csv], ignore_index=True)
print(f"Total sebelum deduplikasi: {len(df_all)} baris")

df_all = df_all.drop_duplicates(subset=['TransactionID'])
print(f"Total setelah deduplikasi: {len(df_all)} baris")

df_all['TransactionDate'] = pd.to_datetime(df_all['TransactionDate'])

# Load ke DWH
print("Loading ke FactTransaction...")
df_all.to_sql('FactTransaction', engine_dwh, if_exists='append', index=False)

print(f"\n✅ FactTransaction berhasil dimuat! {len(df_all)} baris total.")
```

---

## 📊 Task 4: Stored Procedure

### SP 1 — DailyTransaction

Menghitung jumlah transaksi dan total nominal per hari sesuai rentang tanggal.

```sql
CREATE PROCEDURE DailyTransaction
    @start_date DATE,
    @end_date   DATE
AS
BEGIN
    SELECT
        CAST(TransactionDate AS DATE)   AS Date,
        COUNT(*)                        AS TotalTransactions,
        SUM(Amount)                     AS TotalAmount
    FROM FactTransaction
    WHERE CAST(TransactionDate AS DATE)
          BETWEEN @start_date AND @end_date
    GROUP BY CAST(TransactionDate AS DATE)
    ORDER BY Date;
END;
```

**Cara menjalankan:**
```sql
EXEC DailyTransaction
    @start_date = '2024-01-18',
    @end_date   = '2024-01-20';
```

**Contoh output:**

| Date | TotalTransactions | TotalAmount |
|------|-------------------|-------------|
| 2024-01-18 | 4 | 11250000 |
| 2024-01-19 | 3 | 5400000 |
| 2024-01-20 | 4 | 4000000 |

---

### SP 2 — BalancePerCustomer

Menghitung sisa balance per customer berdasarkan riwayat transaksi.

```sql
CREATE PROCEDURE BalancePerCustomer
    @name VARCHAR(100)
AS
BEGIN
    SELECT
        c.CustomerName,
        a.AccountType,
        a.Balance,
        a.Balance + SUM(
            CASE
                WHEN f.TransactionType = 'Deposit'
                THEN f.Amount
                ELSE -f.Amount
            END
        ) AS CurrentBalance
    FROM DimCustomer c
    JOIN DimAccount a
        ON c.CustomerID = a.CustomerID
    JOIN FactTransaction f
        ON a.AccountID = f.AccountID
    WHERE c.CustomerName LIKE '%' + UPPER(@name) + '%'
      AND a.Status = 'active'
    GROUP BY c.CustomerName, a.AccountType, a.Balance;
END;
```

**Cara menjalankan:**
```sql
EXEC BalancePerCustomer @name = 'Shelly';
```

**Contoh output:**

| CustomerName | AccountType | Balance | CurrentBalance |
|--------------|-------------|---------|----------------|
| SHELLY JUWITA | checking | 25000000 | 14000000 |
| SHELLY JUWITA | saving | 1500000 | 1600000 |

---

## 🛠️ Tech Stack

| Tool | Kegunaan |
|------|----------|
| SQL Server + SSMS | Database engine & query editor |
| Python 3.x | ETL scripting |
| pandas | Baca & transformasi data |
| sqlalchemy + pyodbc | Koneksi Python ke SQL Server |
| openpyxl | Baca file Excel |

---

## 📁 Struktur Project

```
project/
│
├── data/
│   ├── transaction_excel.xlsx
│   └── transaction_csv.csv
│
├── etl_dimension.py      # ETL DimBranch, DimCustomer, DimAccount
├── etl_fact.py           # ETL FactTransaction (gabung 3 sumber)
└── README.md
```

---

## ✅ Hasil Verifikasi

```sql
-- Cek tabel DWH
SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE';
-- Output: DimBranch, DimAccount, DimCustomer, FactTransaction

-- Cek jumlah data
SELECT 'DimAccount'  AS Tabel, COUNT(*) AS JumlahBaris FROM DimAccount  UNION ALL
SELECT 'DimBranch'   AS Tabel, COUNT(*) AS JumlahBaris FROM DimBranch   UNION ALL
SELECT 'DimCustomer' AS Tabel, COUNT(*) AS JumlahBaris FROM DimCustomer;

-- Cek duplikat FactTransaction (harus 0 baris)
SELECT TransactionID, COUNT(*) AS Jumlah
FROM FactTransaction
GROUP BY TransactionID
HAVING COUNT(*) > 1;
```
