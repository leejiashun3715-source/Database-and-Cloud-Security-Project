USE EcommerceDB;
GO

-- 1)Administrator/Owner View (plain-text test card numbers are visible by default)
SELECT user_id, user_name, CreditCard_Number FROM dbo.Users;

-- 2) Switch to the view of the account with the lowest privileges (you should see the card number behind the mask).
EXECUTE AS USER = 'app_reader_user';
    SELECT user_id, user_name, CreditCard_Number FROM dbo.Users;

    -- 3) Authorization bypass test: Should result in "Permission denied"
    BEGIN TRY
        DELETE FROM dbo.Audit_Logs;
    END TRY
    BEGIN CATCH
        SELECT ERROR_NUMBER() AS err_no, ERROR_MESSAGE() AS err_msg;
    END CATCH
REVERT;
GO