USE EcommerceDB;
GO

SELECT TOP 5 log_id, user_id, action_type, target_table, record_id, event_time, ip_address
FROM EcommerceDB.dbo.Audit_Logs
ORDER BY log_id DESC;
