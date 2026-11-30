-- Produtos, receitas e embalagem (abas Produtos, Composições, Apresentações e Configurações da planilha).
-- Percentuais em pontos-base (20% = 2000); quantidades em milésimos. Custo e preço NÃO são gravados: são calculados.
CREATE TABLE [data].[t_produto] (
    id            CHAR(36)      NOT NULL CONSTRAINT pk_produto PRIMARY KEY,
    nome          NVARCHAR(120) NOT NULL CONSTRAINT ck_produto_nome CHECK (LEN(nome) >= 2),
    nome_chave    NVARCHAR(240) COLLATE Latin1_General_100_BIN2 NOT NULL
                      CONSTRAINT ck_produto_nome_chave CHECK (LEN(nome_chave) >= 2),
    tipo          NVARCHAR(10)  NOT NULL CONSTRAINT ck_produto_tipo CHECK (tipo IN (N'base', N'kit')),
    indiretos_bp  INT           NOT NULL CONSTRAINT ck_produto_indiretos CHECK (indiretos_bp BETWEEN 0 AND 9999),
    lucro_bp      INT           NOT NULL CONSTRAINT ck_produto_lucro CHECK (lucro_bp BETWEEN 0 AND 9999),
    ativo         BIT           NOT NULL CONSTRAINT df_produto_ativo DEFAULT 1,
    versao        INT           NOT NULL CONSTRAINT df_produto_versao DEFAULT 1,
    criado_em     DATETIME2(3)  NOT NULL,
    atualizado_em DATETIME2(3)  NOT NULL,
    CONSTRAINT uq_produto_nome_chave UNIQUE (nome_chave),
    CONSTRAINT ck_produto_percentuais CHECK (indiretos_bp + lucro_bp < 10000)
);
GO
CREATE TABLE [data].[t_produto_componente] (
    id                    CHAR(36) NOT NULL CONSTRAINT pk_produto_componente PRIMARY KEY,
    produto_id            CHAR(36) NOT NULL CONSTRAINT fk_componente_produto REFERENCES [data].[t_produto] (id),
    materia_prima_id      CHAR(36) NULL CONSTRAINT fk_componente_mp REFERENCES [data].[t_materia_prima] (id),
    produto_componente_id CHAR(36) NULL CONSTRAINT fk_componente_produto_comp REFERENCES [data].[t_produto] (id),
    qtd_milesimos         BIGINT   NOT NULL CONSTRAINT ck_componente_qtd CHECK (qtd_milesimos > 0),
    CONSTRAINT ck_componente_um_so CHECK ((materia_prima_id IS NULL AND produto_componente_id IS NOT NULL)
                                          OR (materia_prima_id IS NOT NULL AND produto_componente_id IS NULL)),
    CONSTRAINT ck_componente_nao_a_si CHECK (produto_componente_id IS NULL OR produto_componente_id <> produto_id)
);
GO
CREATE UNIQUE INDEX uq_componente_mp ON [data].[t_produto_componente] (produto_id, materia_prima_id)
    WHERE materia_prima_id IS NOT NULL;
GO
CREATE UNIQUE INDEX uq_componente_produto ON [data].[t_produto_componente] (produto_id, produto_componente_id)
    WHERE produto_componente_id IS NOT NULL;
GO
CREATE INDEX ix_componente_produto_componente ON [data].[t_produto_componente] (produto_componente_id);
GO
CREATE TABLE [data].[t_produto_embalagem] (
    id               CHAR(36)     NOT NULL CONSTRAINT pk_produto_embalagem PRIMARY KEY,
    produto_id       CHAR(36)     NOT NULL CONSTRAINT fk_embalagem_produto REFERENCES [data].[t_produto] (id),
    apresentacao     NVARCHAR(12) NOT NULL CONSTRAINT ck_embalagem_apresentacao
                         CHECK (apresentacao IN (N'individual', N'kit')),
    materia_prima_id CHAR(36)     NOT NULL CONSTRAINT fk_embalagem_mp REFERENCES [data].[t_materia_prima] (id),
    qtd_milesimos    BIGINT       NOT NULL CONSTRAINT ck_embalagem_qtd CHECK (qtd_milesimos > 0),
    CONSTRAINT uq_embalagem UNIQUE (produto_id, materia_prima_id, apresentacao)
);
GO
CREATE TABLE [data].[t_configuracao] (
    chave         NVARCHAR(60) NOT NULL CONSTRAINT pk_configuracao PRIMARY KEY,
    valor_inteiro BIGINT       NOT NULL
);
GO
INSERT INTO [data].[t_configuracao] (chave, valor_inteiro) VALUES (N'arredondamento_centavos', 50);
GO
CREATE VIEW [app].[v_produto] AS
    SELECT id, nome, nome_chave, tipo, indiretos_bp, lucro_bp, CAST(ativo AS INT) AS ativo, versao,
           criado_em, atualizado_em
    FROM [data].[t_produto];
GO
CREATE VIEW [app].[v_produto_componente] AS
    SELECT c.id, c.produto_id, c.materia_prima_id, c.produto_componente_id, c.qtd_milesimos,
           CASE WHEN c.materia_prima_id IS NULL THEN p.nome ELSE m.nome END AS nome_componente,
           CASE WHEN c.materia_prima_id IS NULL THEN N'un' ELSE m.unidade END AS unidade,
           m.preco_pacote_centavos, m.qtd_pacote_milesimos,
           CAST(CASE WHEN c.materia_prima_id IS NULL THEN p.ativo ELSE m.ativo END AS INT) AS componente_ativo
    FROM [data].[t_produto_componente] c
    LEFT JOIN [data].[t_materia_prima] m ON m.id = c.materia_prima_id
    LEFT JOIN [data].[t_produto] p ON p.id = c.produto_componente_id;
GO
CREATE VIEW [app].[v_produto_embalagem] AS
    SELECT e.id, e.produto_id, e.apresentacao, e.materia_prima_id, e.qtd_milesimos,
           m.nome AS nome_material, m.unidade, m.preco_pacote_centavos, m.qtd_pacote_milesimos,
           CAST(m.ativo AS INT) AS material_ativo
    FROM [data].[t_produto_embalagem] e
    JOIN [data].[t_materia_prima] m ON m.id = e.materia_prima_id;
GO
CREATE VIEW [app].[v_configuracao] AS
    SELECT chave, valor_inteiro FROM [data].[t_configuracao];
GO
CREATE PROCEDURE [app].[usp_produto_criar]
    @id CHAR(36), @nome NVARCHAR(120), @nome_chave NVARCHAR(240), @tipo NVARCHAR(10),
    @indiretos_bp INT, @lucro_bp INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF EXISTS (SELECT 1 FROM [data].[t_produto] WHERE nome_chave = @nome_chave)
            THROW 50101, N'PR_NOME_DUPLICADO', 1;
        INSERT INTO [data].[t_produto] (id, nome, nome_chave, tipo, indiretos_bp, lucro_bp, ativo, versao, criado_em, atualizado_em)
        VALUES (@id, @nome, @nome_chave, @tipo, @indiretos_bp, @lucro_bp, 1, 1, @agora_utc, @agora_utc);
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_atualizar]
    @id CHAR(36), @versao_esperada INT, @nome NVARCHAR(120), @nome_chave NVARCHAR(240), @tipo NVARCHAR(10),
    @indiretos_bp INT, @lucro_bp INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        IF @tipo = N'base' AND EXISTS (SELECT 1 FROM [data].[t_produto_componente]
                                        WHERE produto_id = @id AND produto_componente_id IS NOT NULL)
            THROW 50105, N'PR_TIPO_COM_PRODUTOS', 1;
        IF EXISTS (SELECT 1 FROM [data].[t_produto] WHERE nome_chave = @nome_chave AND id <> @id)
            THROW 50101, N'PR_NOME_DUPLICADO', 1;
        UPDATE [data].[t_produto]
           SET nome = @nome, nome_chave = @nome_chave, tipo = @tipo, indiretos_bp = @indiretos_bp,
               lucro_bp = @lucro_bp, versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @id AND versao = @versao_esperada AND ativo = 1;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_inativar]
    @id CHAR(36), @versao_esperada INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF EXISTS (SELECT 1 FROM [data].[t_produto_componente] c JOIN [data].[t_produto] k ON k.id = c.produto_id
                    WHERE c.produto_componente_id = @id AND k.ativo = 1)
            THROW 50106, N'PR_EM_USO', 1;
        UPDATE [data].[t_produto] SET ativo = 0, versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @id AND versao = @versao_esperada AND ativo = 1;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_reativar]
    @id CHAR(36), @versao_esperada INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        UPDATE [data].[t_produto] SET ativo = 1, versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @id AND versao = @versao_esperada AND ativo = 0;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_componente_adicionar]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT, @materia_prima_id CHAR(36),
    @produto_componente_id CHAR(36), @qtd_milesimos BIGINT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        DECLARE @ciclo INT = 0;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @produto_id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        IF @produto_componente_id IS NOT NULL AND EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND tipo = N'base')
            THROW 50107, N'PR_BASE_SO_MATERIA', 1;
        IF @materia_prima_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WHERE id = @materia_prima_id AND ativo = 1)
            THROW 50108, N'PR_COMPONENTE_INVALIDO', 1;
        IF @produto_componente_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_componente_id AND ativo = 1)
            THROW 50108, N'PR_COMPONENTE_INVALIDO', 1;
        IF @produto_componente_id IS NOT NULL
        BEGIN
            ;WITH descendentes (id) AS (
                SELECT @produto_componente_id
                UNION ALL
                SELECT c.produto_componente_id FROM [data].[t_produto_componente] c JOIN descendentes d ON c.produto_id = d.id
                 WHERE c.produto_componente_id IS NOT NULL)
            SELECT @ciclo = 1 FROM descendentes WHERE id = @produto_id OPTION (MAXRECURSION 200);
            IF @ciclo = 1 THROW 50109, N'PR_CICLO', 1;
        END
        IF EXISTS (SELECT 1 FROM [data].[t_produto_componente] WHERE produto_id = @produto_id
                    AND ((@materia_prima_id IS NOT NULL AND materia_prima_id = @materia_prima_id)
                      OR (@produto_componente_id IS NOT NULL AND produto_componente_id = @produto_componente_id)))
            THROW 50110, N'PR_COMPONENTE_DUPLICADO', 1;
        INSERT INTO [data].[t_produto_componente] (id, produto_id, materia_prima_id, produto_componente_id, qtd_milesimos)
        VALUES (@id, @produto_id, @materia_prima_id, @produto_componente_id, @qtd_milesimos);
        UPDATE [data].[t_produto] SET versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @produto_id AND versao = @versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_componente_alterar]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT, @qtd_milesimos BIGINT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @produto_id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        UPDATE [data].[t_produto_componente] SET qtd_milesimos = @qtd_milesimos WHERE id = @id AND produto_id = @produto_id;
        IF @@ROWCOUNT <> 1 THROW 50111, N'PR_LINHA_NAO_ENCONTRADA', 1;
        UPDATE [data].[t_produto] SET versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @produto_id AND versao = @versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_componente_remover]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @produto_id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        DELETE FROM [data].[t_produto_componente] WHERE id = @id AND produto_id = @produto_id;
        IF @@ROWCOUNT <> 1 THROW 50111, N'PR_LINHA_NAO_ENCONTRADA', 1;
        UPDATE [data].[t_produto] SET versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @produto_id AND versao = @versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_embalagem_adicionar]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT, @apresentacao NVARCHAR(12),
    @materia_prima_id CHAR(36), @qtd_milesimos BIGINT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @produto_id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WHERE id = @materia_prima_id AND ativo = 1)
            THROW 50108, N'PR_COMPONENTE_INVALIDO', 1;
        IF EXISTS (SELECT 1 FROM [data].[t_produto_embalagem] WHERE produto_id = @produto_id
                    AND materia_prima_id = @materia_prima_id AND apresentacao = @apresentacao)
            THROW 50110, N'PR_COMPONENTE_DUPLICADO', 1;
        INSERT INTO [data].[t_produto_embalagem] (id, produto_id, apresentacao, materia_prima_id, qtd_milesimos)
        VALUES (@id, @produto_id, @apresentacao, @materia_prima_id, @qtd_milesimos);
        UPDATE [data].[t_produto] SET versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @produto_id AND versao = @versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_embalagem_alterar]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT, @qtd_milesimos BIGINT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @produto_id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        UPDATE [data].[t_produto_embalagem] SET qtd_milesimos = @qtd_milesimos WHERE id = @id AND produto_id = @produto_id;
        IF @@ROWCOUNT <> 1 THROW 50111, N'PR_LINHA_NAO_ENCONTRADA', 1;
        UPDATE [data].[t_produto] SET versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @produto_id AND versao = @versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_produto_embalagem_remover]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WITH (UPDLOCK, HOLDLOCK) WHERE id = @produto_id)
            THROW 50102, N'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND ativo = 1)
            THROW 50103, N'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id = @produto_id AND versao = @versao_esperada)
            THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        DELETE FROM [data].[t_produto_embalagem] WHERE id = @id AND produto_id = @produto_id;
        IF @@ROWCOUNT <> 1 THROW 50111, N'PR_LINHA_NAO_ENCONTRADA', 1;
        UPDATE [data].[t_produto] SET versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @produto_id AND versao = @versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50104, N'PR_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_configuracao_definir]
    @chave NVARCHAR(60), @valor_inteiro BIGINT
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        UPDATE [data].[t_configuracao] SET valor_inteiro = @valor_inteiro WHERE chave = @chave AND @valor_inteiro > 0;
        IF @@ROWCOUNT <> 1 THROW 50112, N'PR_DADOS_INVALIDOS', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
