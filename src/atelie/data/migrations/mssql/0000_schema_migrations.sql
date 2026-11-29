-- Controle de versões do esquema. Escrito somente pelo migrador (principal db_migrator).
-- Esquema [data] = tabelas (nenhum acesso direto do app); esquema [app] = views e procedures.
IF SCHEMA_ID(N'data') IS NULL EXEC(N'CREATE SCHEMA [data] AUTHORIZATION dbo');
IF SCHEMA_ID(N'app')  IS NULL EXEC(N'CREATE SCHEMA [app]  AUTHORIZATION dbo');
GO
CREATE TABLE [data].[schema_migrations] (
    versao       INT           NOT NULL CONSTRAINT pk_schema_migrations PRIMARY KEY,
    nome         NVARCHAR(200) NOT NULL,
    checksum     CHAR(64)      NOT NULL,
    aplicado_em  DATETIME2(3)  NOT NULL,
    aplicado_por NVARCHAR(200) NOT NULL
);
GO
CREATE VIEW [app].[v_schema_version] AS
    SELECT COALESCE(MAX(versao), 0) AS versao FROM [data].[schema_migrations];
GO
