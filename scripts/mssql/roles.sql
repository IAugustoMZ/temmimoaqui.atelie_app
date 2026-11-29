-- Papéis do SQL Server/Azure SQL (NÃO é migration: depende do ambiente).
-- app_role: o app só lê views e executa procedures; não toca nas tabelas nem altera esquema.
CREATE ROLE app_role;
GRANT SELECT  ON SCHEMA::app TO app_role;   -- views (v_*)
GRANT EXECUTE ON SCHEMA::app TO app_role;   -- procedures (usp_*)
DENY  SELECT, INSERT, UPDATE, DELETE, ALTER, REFERENCES ON SCHEMA::data TO app_role;
DENY  CREATE TABLE, CREATE VIEW, CREATE PROCEDURE, ALTER ANY SCHEMA TO app_role;
GO
