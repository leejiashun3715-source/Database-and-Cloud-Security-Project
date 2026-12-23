USE EcommerceDB;
GO

-- 1) Ensure that the `CreditCard_Number` in `Payments` is also masked for restricted accounts.
EXECUTE AS USER = 'app_reader_user';
    SELECT payment_id, order_id, user_id, CreditCard_Number, amount_paid, payment_status
    FROM dbo.Payments;
REVERT;
GO

-- 2) Test whether the audit-writing role (`role_audit_writer`) can successfully write to `Audit_Logs`.
IF DATABASE_PRINCIPAL_ID('audit_writer_user') IS NULL
    CREATE USER audit_writer_user WITHOUT LOGIN;
GO

ALTER ROLE role_audit_writer ADD MEMBER audit_writer_user;
GO

EXECUTE AS USER = 'audit_writer_user';
    INSERT INTO dbo.Audit_Logs (user_id, action_type, target_table, record_id, event_time, ip_address)
    VALUES (2, 'DDM_RBAC_CHECK', 'Payments', '1', GETDATE(), '127.0.0.1');
REVERT;
GO

-- 3) Reviewing Audit_Logs from an Administrator's Perspective (Verifying Audit Trails)
SELECT TOP 5 log_id, user_id, action_type, target_table, record_id, event_time, ip_address
FROM dbo.Audit_Logs
ORDER BY log_id DESC;
GO