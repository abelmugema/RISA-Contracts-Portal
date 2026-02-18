"""
RISA Framework Contracts Portal –
---------------------------------------------------------------
GOVERNMENT-GRADE DATABASE MODULE

Responsibilities:
- Database connection management
- Bootstrap tables (Users, Roles, UserRoles, AuditTrail, FrameworkContracts)
- User & role queries
- Contracts queries
- Audit logging for all critical actions

Author: RISA IT Team 
"""

import json
from typing import Optional, List
import pandas as pd
import pyodbc
import streamlit as st

# ============================================================
# 1) DATABASE CONNECTION
# ============================================================
@st.cache_resource
def get_conn():
    """
    Establish a cached connection to the SQL Server database.
    Returns:
        pyodbc.Connection: Active DB connection.
    """
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        "SERVER=localhost;"
        "DATABASE=Framework_ContractsDB;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )


# ============================================================
# 2) BOOTSTRAP TABLES (create if not exist)
# ============================================================
def ensure_tables():
    conn = get_conn()
    cur = conn.cursor()

    # AuditTrail
    cur.execute("""
    IF OBJECT_ID('dbo.AuditTrail', 'U') IS NULL
    BEGIN
        CREATE TABLE dbo.AuditTrail (
            AuditID INT IDENTITY(1,1) PRIMARY KEY,
            ActionType NVARCHAR(50) NOT NULL,
            TableName NVARCHAR(60) NOT NULL,
            RecordID INT NULL,
            ActionBy NVARCHAR(200) NULL,
            ActionAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME(),
            Details NVARCHAR(MAX) NULL
        );
    END
    """)

    # Users
    cur.execute("""
    IF OBJECT_ID('dbo.Users','U') IS NULL
    BEGIN
        CREATE TABLE dbo.Users(
            UserID INT IDENTITY(1,1) PRIMARY KEY,
            Email NVARCHAR(200) NOT NULL UNIQUE,
            FullName NVARCHAR(200) NOT NULL,
            PasswordHash NVARCHAR(200) NOT NULL,
            IsActive BIT NOT NULL DEFAULT 1,
            CreatedAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME(),
            UpdatedAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME()
        );
    END
    """)

    # Roles
    cur.execute("""
    IF OBJECT_ID('dbo.Roles','U') IS NULL
    BEGIN
        CREATE TABLE dbo.Roles(
            RoleID INT IDENTITY(1,1) PRIMARY KEY,
            RoleName NVARCHAR(50) NOT NULL UNIQUE
        );
    END
    """)

    # Seed roles
    for role in ["ADMIN", "MANAGER", "VIEWER"]:
        cur.execute("IF NOT EXISTS (SELECT 1 FROM dbo.Roles WHERE RoleName=?) INSERT INTO dbo.Roles(RoleName) VALUES (?)", role, role)

    # UserRoles
    cur.execute("""
    IF OBJECT_ID('dbo.UserRoles','U') IS NULL
    BEGIN
        CREATE TABLE dbo.UserRoles(
            UserID INT NOT NULL,
            RoleID INT NOT NULL,
            CONSTRAINT PK_UserRoles PRIMARY KEY(UserID, RoleID),
            CONSTRAINT FK_UR_User FOREIGN KEY(UserID) REFERENCES dbo.Users(UserID),
            CONSTRAINT FK_UR_Role FOREIGN KEY(RoleID) REFERENCES dbo.Roles(RoleID)
        );
    END
    """)

    # FrameworkContracts
    cur.execute("""
    IF OBJECT_ID('dbo.FrameworkContracts','U') IS NULL
    BEGIN
        CREATE TABLE dbo.FrameworkContracts(
            ContractID INT IDENTITY(1,1) PRIMARY KEY,
            ContractTitle NVARCHAR(500) NOT NULL,
            Supplier NVARCHAR(300) NOT NULL,
            ContractSigningDate DATE NOT NULL,
            ContractExpirationDate DATE NOT NULL,
            ContractManager NVARCHAR(200) NOT NULL,
            ContractManagerEmail NVARCHAR(200) NOT NULL,
            ResponsibleStaff NVARCHAR(200) NULL,
            ResponsibleStaffEmail NVARCHAR(200) NULL,
            Notes NVARCHAR(MAX) NULL,
            CreatedAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME(),
            UpdatedAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME()
        );
    END
    """)

    conn.commit()


# ============================================================
# 3) AUDIT LOGGING
# ============================================================
def log_audit(action_type: str, table: str, record_id: Optional[int], action_by: str, details: dict):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO dbo.AuditTrail(ActionType, TableName, RecordID, ActionBy, Details)
        VALUES (?, ?, ?, ?, ?)
    """, action_type, table, record_id, action_by, json.dumps(details, default=str))
    conn.commit()


# ============================================================
# 4) USER & ROLE QUERIES
# ============================================================
def get_user_by_email(email: str) -> Optional[dict]:
    """
    Fetch user details by email.

    Returns:
        dict or None
    """
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT UserID, Email, FullName, PasswordHash, IsActive
        FROM dbo.Users
        WHERE LOWER(Email) = LOWER(?)
    """, email)
    row = cur.fetchone()
    if row:
        return {
            "user_id": row[0],
            "email": row[1],
            "full_name": row[2],
            "password_hash": row[3],
            "active": row[4]
        }
    return None


def get_user_roles(user_id: int) -> List[str]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT r.RoleName
        FROM dbo.UserRoles ur
        JOIN dbo.Roles r ON r.RoleID = ur.RoleID
        WHERE ur.UserID = ?
    """, user_id)
    return [r[0] for r in cur.fetchall()]


# ============================================================
# 5) CONTRACT QUERIES
# ============================================================
def load_contracts() -> pd.DataFrame:
    conn = get_conn()
    q = """
    SELECT
        ContractID,
        ContractTitle,
        Supplier,
        ContractSigningDate,
        ContractExpirationDate,
        ContractManager,
        ContractManagerEmail,
        ResponsibleStaff,
        ResponsibleStaffEmail,
        Notes,
        CreatedAt,
        UpdatedAt,
        DATEDIFF(DAY, CAST(GETDATE() AS DATE), ContractExpirationDate) AS DaysLeft,
        CASE
            WHEN ContractExpirationDate < CAST(GETDATE() AS DATE) THEN 'EXPIRED'
            WHEN ContractExpirationDate <= DATEADD(DAY, 30, CAST(GETDATE() AS DATE)) THEN 'DUE_30_DAYS'
            WHEN ContractExpirationDate <= DATEADD(DAY, 60, CAST(GETDATE() AS DATE)) THEN 'DUE_60_DAYS'
            ELSE 'ACTIVE'
        END AS Status
    FROM dbo.FrameworkContracts
    """
    return pd.read_sql(q, conn)


def is_duplicate(title: str, supplier: str, exp_date) -> bool:
    """
    Check for duplicate contract (case-insensitive)
    """
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(1)
        FROM dbo.FrameworkContracts
        WHERE LOWER(ContractTitle) = LOWER(?) AND LOWER(Supplier) = LOWER(?) AND ContractExpirationDate = ?
    """, title, supplier, exp_date)
    result = cur.fetchone()
    return result[0] > 0 if result else False


def insert_contract(data: dict, action_by: str) -> int:
    """
    Insert a new contract and log audit.
    """
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO dbo.FrameworkContracts
        (ContractTitle, Supplier, ContractSigningDate, ContractExpirationDate,
         ContractManager, ContractManagerEmail, ResponsibleStaff, ResponsibleStaffEmail,
         Notes, UpdatedAt)
        OUTPUT INSERTED.ContractID
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        data["ContractTitle"],
        data["Supplier"],
        data["ContractSigningDate"],
        data["ContractExpirationDate"],
        data["ContractManager"],
        data["ContractManagerEmail"],
        data.get("ResponsibleStaff"),
        data.get("ResponsibleStaffEmail"),
        data.get("Notes"),
        pd.Timestamp.now()
    )
    new_id = cur.fetchone()[0] # type: ignore
    conn.commit()
    log_audit("INSERT", "FrameworkContracts", new_id, action_by, data)
    return new_id


# ============================================================
# 6) ADMIN – USER MANAGEMENT
# ============================================================
def admin_create_user(email: str, full_name: str, password_hash: str, role: str, created_by: str) -> int:
    conn = get_conn()
    cur = conn.cursor()

    # Insert user
    cur.execute("""
        INSERT INTO dbo.Users(Email, FullName, PasswordHash, IsActive)
        OUTPUT INSERTED.UserID
        VALUES (?, ?, ?, 1)
    """, email, full_name, password_hash)
    user_id = cur.fetchone()[0] # type: ignore

    # Assign role
    cur.execute("SELECT RoleID FROM dbo.Roles WHERE RoleName = ?", role)
    role_id = cur.fetchone()[0] # pyright: ignore[reportOptionalSubscript]
    cur.execute("INSERT INTO dbo.UserRoles(UserID, RoleID) VALUES (?, ?)", user_id, role_id)

    conn.commit()

    log_audit("CREATE_USER", "Users", user_id, created_by, {"email": email, "role": role})
    return user_id


def admin_set_active(user_id: int, is_active: bool, action_by: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE dbo.Users SET IsActive = ? WHERE UserID = ?", int(is_active), user_id)
    conn.commit()
    log_audit("USER_ACTIVE_CHANGED", "Users", user_id, action_by, {"is_active": is_active})
