-- Produtos, receitas e embalagem (abas Produtos, Composições, Apresentações e Configurações da planilha).
-- Percentuais em pontos-base (20% = 2000); quantidades em milésimos. Custo e preço NÃO são gravados: são calculados.
CREATE TABLE t_produto (
    id            TEXT    NOT NULL PRIMARY KEY CHECK (length(id) = 36),
    nome          TEXT    NOT NULL CHECK (length(nome) BETWEEN 2 AND 120),
    nome_chave    TEXT    NOT NULL CHECK (length(nome_chave) BETWEEN 2 AND 240),
    tipo          TEXT    NOT NULL CHECK (tipo IN ('base', 'kit')),
    indiretos_bp  INTEGER NOT NULL CHECK (indiretos_bp BETWEEN 0 AND 9999),
    lucro_bp      INTEGER NOT NULL CHECK (lucro_bp BETWEEN 0 AND 9999),
    ativo         INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    versao        INTEGER NOT NULL DEFAULT 1,
    criado_em     TEXT    NOT NULL,
    atualizado_em TEXT    NOT NULL,
    CONSTRAINT uq_produto_nome_chave UNIQUE (nome_chave),
    CONSTRAINT ck_produto_percentuais CHECK (indiretos_bp + lucro_bp < 10000)
);

CREATE TABLE t_produto_componente (
    id                    TEXT    NOT NULL PRIMARY KEY CHECK (length(id) = 36),
    produto_id            TEXT    NOT NULL REFERENCES t_produto (id),
    materia_prima_id      TEXT    NULL REFERENCES t_materia_prima (id),
    produto_componente_id TEXT    NULL REFERENCES t_produto (id),
    qtd_milesimos         INTEGER NOT NULL CHECK (qtd_milesimos > 0),
    CONSTRAINT ck_componente_um_so CHECK ((materia_prima_id IS NULL) <> (produto_componente_id IS NULL)),
    CONSTRAINT ck_componente_nao_a_si CHECK (produto_componente_id IS NULL OR produto_componente_id <> produto_id)
);
CREATE UNIQUE INDEX uq_componente_mp ON t_produto_componente (produto_id, materia_prima_id)
    WHERE materia_prima_id IS NOT NULL;
CREATE UNIQUE INDEX uq_componente_produto ON t_produto_componente (produto_id, produto_componente_id)
    WHERE produto_componente_id IS NOT NULL;
CREATE INDEX ix_componente_produto_componente ON t_produto_componente (produto_componente_id);

CREATE TABLE t_produto_embalagem (
    id               TEXT    NOT NULL PRIMARY KEY CHECK (length(id) = 36),
    produto_id       TEXT    NOT NULL REFERENCES t_produto (id),
    apresentacao     TEXT    NOT NULL CHECK (apresentacao IN ('individual', 'kit')),
    materia_prima_id TEXT    NOT NULL REFERENCES t_materia_prima (id),
    qtd_milesimos    INTEGER NOT NULL CHECK (qtd_milesimos > 0),
    CONSTRAINT uq_embalagem UNIQUE (produto_id, materia_prima_id, apresentacao)
);

CREATE TABLE t_configuracao (
    chave         TEXT    NOT NULL PRIMARY KEY CHECK (length(chave) BETWEEN 1 AND 60),
    valor_inteiro INTEGER NOT NULL
);
INSERT INTO t_configuracao (chave, valor_inteiro) VALUES ('arredondamento_centavos', 50);

CREATE VIEW v_produto AS
    SELECT id, nome, nome_chave, tipo, indiretos_bp, lucro_bp, ativo, versao, criado_em, atualizado_em
    FROM t_produto;

CREATE VIEW v_produto_componente AS
    SELECT c.id, c.produto_id, c.materia_prima_id, c.produto_componente_id, c.qtd_milesimos,
           CASE WHEN c.materia_prima_id IS NULL THEN p.nome ELSE m.nome END AS nome_componente,
           CASE WHEN c.materia_prima_id IS NULL THEN 'un' ELSE m.unidade END AS unidade,
           m.preco_pacote_centavos, m.qtd_pacote_milesimos,
           CASE WHEN c.materia_prima_id IS NULL THEN p.ativo ELSE m.ativo END AS componente_ativo
    FROM t_produto_componente c
    LEFT JOIN t_materia_prima m ON m.id = c.materia_prima_id
    LEFT JOIN t_produto p ON p.id = c.produto_componente_id;

CREATE VIEW v_produto_embalagem AS
    SELECT e.id, e.produto_id, e.apresentacao, e.materia_prima_id, e.qtd_milesimos,
           m.nome AS nome_material, m.unidade, m.preco_pacote_centavos, m.qtd_pacote_milesimos,
           m.ativo AS material_ativo
    FROM t_produto_embalagem e
    JOIN t_materia_prima m ON m.id = e.materia_prima_id;

CREATE VIEW v_configuracao AS
    SELECT chave, valor_inteiro FROM t_configuracao;
