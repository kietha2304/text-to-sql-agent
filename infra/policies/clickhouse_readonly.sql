-- Read-only ClickHouse user for the gateway. Run as an admin.
-- Change the password, and the database name if yours is not `analytics`.
--
-- readonly = 1 refuses writes and changes to settings. The gateway needs the three settings that
-- follow it for correct answers, and may only choose the time limit, up to 2 minutes.

CREATE USER agent_ro IDENTIFIED WITH sha256_password BY 'CHANGE_ME' SETTINGS
    readonly = 1,
    join_use_nulls = 1,
    prefer_column_name_to_alias = 1,
    cast_keep_nullable = 1,
    max_execution_time = 30 MAX 120 CHANGEABLE_IN_READONLY;
GRANT SELECT ON analytics.* TO agent_ro;
