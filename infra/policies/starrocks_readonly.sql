-- Read-only StarRocks user for the gateway. Run as an admin.
-- Change the password, and the database name if yours is not `analytics`.
--
-- StarRocks still lets a SELECT-only user create temporary tables, so the
-- gateway's SQL guard is needed as well as this.

CREATE USER 'agent_ro'@'%' IDENTIFIED BY 'CHANGE_ME';
GRANT SELECT ON ALL TABLES IN DATABASE analytics TO USER 'agent_ro'@'%';
