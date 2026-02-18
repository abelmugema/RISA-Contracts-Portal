"""
RISA Framework Contracts Portal - Contract Expiry Email Notifier

Responsibilities:
- Sends automated email reminders for contracts expiring within next 10 days.
- Prevents duplicate emails using NotificationLog.
- Records accountability in AuditTrail.
- Uses secure SMTP credentials from environment variables.
- Designed for government-grade deployment.

Author: RISA IT Team (Refactored by Abel's Consultant)
"""

import os
import smtplib
import pyodbc
import pandas as pd
from email.message import EmailMessage
from datetime import datetime

# ----------------------------
# CONFIG
# ----------------------------
SERVER = "localhost"
DB = "Framework_ContractsDB"

# SMTP configuration from environment variables
SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")
SENDER = os.getenv("SMTP_SENDER", SMTP_USER)

NOTICE_TYPE = "DUE_30_DAYS"


def assert_config():
    """Fail early if SMTP configuration is missing."""
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASS:
        raise ValueError("Missing SMTP configuration. Check environment variables.")
    if SMTP_USER is None or SMTP_PASS is None:
        raise ValueError("SMTP_USER and SMTP_PASS must not be None.")


def get_conn():
    """Establish a connection to SQL Server."""
    return pyodbc.connect(
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={SERVER};DATABASE={DB};"
        "Trusted_Connection=yes;TrustServerCertificate=yes;"
    )


def ensure_tables(conn):
    """Ensure NotificationLog and AuditTrail tables exist."""
    cur = conn.cursor()

    # NotificationLog
    cur.execute('''
IF OBJECT_ID('dbo.NotificationLog', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.NotificationLog (
        NotificationID INT IDENTITY(1,1) PRIMARY KEY,
        ContractID INT NOT NULL,
        NoticeType NVARCHAR(50) NOT NULL,
        SentTo NVARCHAR(200) NOT NULL,
        SentAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME()
    )
END
''')
    # AuditTrail (already exists in main DB)
    cur.execute('''
IF OBJECT_ID('dbo.AuditTrail', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.AuditTrail (
        AuditID INT IDENTITY(1,1) PRIMARY KEY,
        ActionType NVARCHAR(20) NOT NULL,
        TableName NVARCHAR(50) NOT NULL,
        RecordID INT NULL,
        ActionBy NVARCHAR(150) NULL,
        ActionAt DATETIME2(7) NOT NULL DEFAULT SYSDATETIME(),
        Details NVARCHAR(MAX) NULL
    )
END
''')
    conn.commit()


def load_due_contracts(conn) -> pd.DataFrame:
    """Return contracts expiring within the next 10 days."""
    sql = '''
SELECT
    ContractID,
    ContractTitle,
    Supplier,
    ContractExpirationDate,
    ContractManager,
    ContractManagerEmail,
    ResponsibleStaff,
    ResponsibleStaffEmail,
    DATEDIFF(DAY, CAST(GETDATE() AS DATE), ContractExpirationDate) AS DaysLeft
FROM dbo.FrameworkContracts
WHERE ContractExpirationDate >= CAST(GETDATE() AS DATE)
  AND ContractExpirationDate <= DATEADD(DAY, 30, CAST(GETDATE() AS DATE))
'''
    return pd.read_sql(sql, conn)


def already_sent(conn, contract_id, email):
    """Check if email has already been sent for this contract and notice type."""
    cur = conn.cursor()
    cur.execute('''
SELECT COUNT(1)
FROM dbo.NotificationLog
WHERE ContractID=? AND NoticeType=? AND SentTo=?
''', contract_id, NOTICE_TYPE, email)
    return cur.fetchone()[0] > 0


def mark_sent(conn, contract_id, email):
    """Record that a notification was sent."""
    cur = conn.cursor()
    cur.execute('''
INSERT INTO dbo.NotificationLog (ContractID, NoticeType, SentTo)
VALUES (?, ?, ?)
''', contract_id, NOTICE_TYPE, email)
    conn.commit()


def log_audit(conn, contract_id, email, details):
    """Record an audit trail entry."""
    cur = conn.cursor()
    cur.execute('''
INSERT INTO dbo.AuditTrail (ActionType, TableName, RecordID, ActionBy, Details)
VALUES ('EMAIL_SENT', 'FrameworkContracts', ?, 'SYSTEM', ?)
''', contract_id, details)
    conn.commit()


def send_email(to_addr, subject, body, cc_addrs=None):
    """Send an email via SMTP with optional CC."""
    if not to_addr or "@" not in to_addr:
        return

    if not SMTP_HOST:
        print("Error: SMTP_HOST is not configured")
        return

    msg = EmailMessage()
    msg["From"] = SENDER
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    cc_list = [c for c in (cc_addrs or []) if c and "@" in c]
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)

    recipients = [to_addr] + cc_list
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as s:
            s.ehlo()
            s.starttls()
            if SMTP_USER is not None and SMTP_PASS is not None:
                s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg, to_addrs=recipients)
    except Exception as e:
        print(f"Failed to send email to {to_addr}: {e}")


def main():
    """Main execution: find contracts, send emails, log actions."""
    assert_config()
    conn = get_conn()
    ensure_tables(conn)

    df = load_due_contracts(conn)
    sent_count, skipped_count = 0, 0

    for _, row in df.iterrows():
        cid = int(row["ContractID"])
        email = str(row["ContractManagerEmail"]).strip()

        if not email or "@" not in email or already_sent(conn, cid, email):
            skipped_count += 1
            continue

        days_left = int(row["DaysLeft"])
        subject = f"Contract Expiry Notice: {row['ContractTitle']} expires in {days_left} day(s)"
        body = f"""Dear {row['ContractManager']},

This is an automated reminder from the RISA Framework Contracts Management Portal.

Contract Details:
- Title: {row['ContractTitle']}
- Supplier: {row['Supplier']}
- Expiration Date: {row['ContractExpirationDate']}
- Days Remaining: {days_left}

Action Required:
Please initiate renewal or closure follow-up according to procurement procedures.

Regards,
RISA Framework Contracts Management Portal Team
This is an automated message. Please do not reply to this email.
"""
        cc_list = None
        raw_cc = str(row.get("ResponsibleStaffEmail", "")).strip()

        if raw_cc:
            cc_list = [
                e.strip()
                for e in raw_cc.replace(";", ",").split(",")
                if e.strip() and "@" in e
           ]

        send_email(email, subject, body, cc_addrs=cc_list)
        mark_sent(conn, cid, email)
        if cc_list:
            for cc in cc_list:
                mark_sent(conn, cid, cc)

        details = f"{NOTICE_TYPE} notice sent to {email}"
        if cc_list:
            details += f" and CC to {', '.join(cc_list)}"
        log_audit(conn, cid, email, details)
        sent_count += 1

    conn.close()
    print(f"Done: Sent {sent_count}, Skipped {skipped_count}")


if __name__ == "__main__":
    main()
