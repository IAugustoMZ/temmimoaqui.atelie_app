-- Controle de versões do esquema. Escrito somente pelo migrador.
CREATE TABLE schema_migrations (
    versao       INTEGER NOT NULL PRIMARY KEY,
    nome         TEXT    NOT NULL,
    checksum     TEXT    NOT NULL,
    aplicado_em  TEXT    NOT NULL,
    aplicado_por TEXT    NOT NULL
);
CREATE VIEW v_schema_version AS
    SELECT COALESCE(MAX(versao), 0) AS versao FROM schema_migrations;
