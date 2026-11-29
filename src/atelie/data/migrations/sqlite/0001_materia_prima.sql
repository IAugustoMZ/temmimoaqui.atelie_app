-- Matérias-primas (aba MatériasPrimas da planilha). Dinheiro em centavos, quantidade em milésimos.
CREATE TABLE t_unidade_medida (
    codigo    TEXT    NOT NULL PRIMARY KEY CHECK (length(codigo) BETWEEN 1 AND 10),
    descricao TEXT    NOT NULL,
    ordem     INTEGER NOT NULL
);
INSERT INTO t_unidade_medida (codigo, descricao, ordem) VALUES
    ('un', 'unidade', 1), ('m', 'metro', 2), ('mL', 'mililitro', 3),
    ('kg', 'quilograma', 4), ('L', 'litro', 5), ('g', 'grama', 6);

CREATE TABLE t_materia_prima (
    id                    TEXT    NOT NULL PRIMARY KEY CHECK (length(id) = 36),
    nome                  TEXT    NOT NULL CHECK (length(nome) BETWEEN 2 AND 120),
    nome_chave            TEXT    NOT NULL CHECK (length(nome_chave) BETWEEN 2 AND 240),
    preco_pacote_centavos INTEGER NOT NULL CHECK (preco_pacote_centavos >= 0),
    qtd_pacote_milesimos  INTEGER NOT NULL CHECK (qtd_pacote_milesimos > 0),
    unidade               TEXT    NOT NULL REFERENCES t_unidade_medida (codigo),
    link_compra           TEXT    NULL CHECK (link_compra IS NULL OR (length(link_compra) <= 2048
                              AND (link_compra LIKE 'http://%' OR link_compra LIKE 'https://%'))),
    ativo                 INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    versao                INTEGER NOT NULL DEFAULT 1,
    criado_em             TEXT    NOT NULL,
    atualizado_em         TEXT    NOT NULL,
    CONSTRAINT uq_materia_prima_nome_chave UNIQUE (nome_chave)
);

CREATE TABLE t_materia_prima_preco_historico (
    id                    TEXT    NOT NULL PRIMARY KEY CHECK (length(id) = 36),
    materia_prima_id      TEXT    NOT NULL REFERENCES t_materia_prima (id),
    preco_pacote_centavos INTEGER NOT NULL CHECK (preco_pacote_centavos >= 0),
    qtd_pacote_milesimos  INTEGER NOT NULL CHECK (qtd_pacote_milesimos > 0),
    unidade               TEXT    NOT NULL REFERENCES t_unidade_medida (codigo),
    registrado_em         TEXT    NOT NULL,
    motivo                TEXT    NOT NULL CHECK (motivo IN ('criacao', 'edicao'))
);
CREATE INDEX ix_mp_historico_mp ON t_materia_prima_preco_historico (materia_prima_id, registrado_em);

CREATE VIEW v_unidade_medida AS
    SELECT codigo, descricao, ordem FROM t_unidade_medida;

CREATE VIEW v_materia_prima AS
    SELECT id, nome, nome_chave, preco_pacote_centavos, qtd_pacote_milesimos, unidade, link_compra,
           ativo, versao, criado_em, atualizado_em
    FROM t_materia_prima;

CREATE VIEW v_materia_prima_preco_historico AS
    SELECT id, materia_prima_id, preco_pacote_centavos, qtd_pacote_milesimos, unidade,
           registrado_em, motivo
    FROM t_materia_prima_preco_historico;
