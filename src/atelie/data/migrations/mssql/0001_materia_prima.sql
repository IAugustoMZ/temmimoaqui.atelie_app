-- Matérias-primas (aba MatériasPrimas da planilha). Dinheiro em centavos, quantidade em milésimos.
CREATE TABLE [data].[t_unidade_medida] (
    codigo    NVARCHAR(10) NOT NULL CONSTRAINT pk_unidade_medida PRIMARY KEY,
    descricao NVARCHAR(60) NOT NULL,
    ordem     INT          NOT NULL
);
GO
INSERT INTO [data].[t_unidade_medida] (codigo, descricao, ordem) VALUES
    (N'un', N'unidade', 1), (N'm', N'metro', 2), (N'mL', N'mililitro', 3),
    (N'kg', N'quilograma', 4), (N'L', N'litro', 5), (N'g', N'grama', 6);
GO
CREATE TABLE [data].[t_materia_prima] (
    id                    CHAR(36)       NOT NULL CONSTRAINT pk_materia_prima PRIMARY KEY,
    nome                  NVARCHAR(120)  NOT NULL CONSTRAINT ck_mp_nome CHECK (LEN(nome) >= 2),
    nome_chave            NVARCHAR(240)  COLLATE Latin1_General_100_BIN2 NOT NULL
                              CONSTRAINT ck_mp_nome_chave CHECK (LEN(nome_chave) >= 2),
    preco_pacote_centavos BIGINT         NOT NULL CONSTRAINT ck_mp_preco CHECK (preco_pacote_centavos >= 0),
    qtd_pacote_milesimos  BIGINT         NOT NULL CONSTRAINT ck_mp_qtd CHECK (qtd_pacote_milesimos > 0),
    unidade               NVARCHAR(10)   NOT NULL CONSTRAINT fk_mp_unidade
                              REFERENCES [data].[t_unidade_medida] (codigo),
    link_compra           NVARCHAR(2048) NULL CONSTRAINT ck_mp_link
                              CHECK (link_compra IS NULL OR link_compra LIKE N'http://%' OR link_compra LIKE N'https://%'),
    ativo                 BIT            NOT NULL CONSTRAINT df_mp_ativo DEFAULT 1,
    versao                INT            NOT NULL CONSTRAINT df_mp_versao DEFAULT 1,
    criado_em             DATETIME2(3)   NOT NULL,
    atualizado_em         DATETIME2(3)   NOT NULL,
    CONSTRAINT uq_materia_prima_nome_chave UNIQUE (nome_chave)
);
GO
CREATE TABLE [data].[t_materia_prima_preco_historico] (
    id                    CHAR(36)     NOT NULL CONSTRAINT pk_mp_historico PRIMARY KEY,
    materia_prima_id      CHAR(36)     NOT NULL CONSTRAINT fk_mp_historico_mp
                              REFERENCES [data].[t_materia_prima] (id),
    preco_pacote_centavos BIGINT       NOT NULL CONSTRAINT ck_mph_preco CHECK (preco_pacote_centavos >= 0),
    qtd_pacote_milesimos  BIGINT       NOT NULL CONSTRAINT ck_mph_qtd CHECK (qtd_pacote_milesimos > 0),
    unidade               NVARCHAR(10) NOT NULL CONSTRAINT fk_mph_unidade
                              REFERENCES [data].[t_unidade_medida] (codigo),
    registrado_em         DATETIME2(3) NOT NULL,
    motivo                NVARCHAR(10) NOT NULL CONSTRAINT ck_mph_motivo CHECK (motivo IN (N'criacao', N'edicao'))
);
GO
CREATE INDEX ix_mp_historico_mp ON [data].[t_materia_prima_preco_historico] (materia_prima_id, registrado_em);
GO
CREATE VIEW [app].[v_unidade_medida] AS
    SELECT codigo, descricao, ordem FROM [data].[t_unidade_medida];
GO
CREATE VIEW [app].[v_materia_prima] AS
    SELECT id, nome, nome_chave, preco_pacote_centavos, qtd_pacote_milesimos, unidade, link_compra,
           CAST(ativo AS INT) AS ativo, versao, criado_em, atualizado_em
    FROM [data].[t_materia_prima];
GO
CREATE VIEW [app].[v_materia_prima_preco_historico] AS
    SELECT id, materia_prima_id, preco_pacote_centavos, qtd_pacote_milesimos, unidade,
           registrado_em, motivo
    FROM [data].[t_materia_prima_preco_historico];
GO
CREATE PROCEDURE [app].[usp_materia_prima_criar]
    @id CHAR(36), @nome NVARCHAR(120), @nome_chave NVARCHAR(240),
    @preco_pacote_centavos BIGINT, @qtd_pacote_milesimos BIGINT, @unidade NVARCHAR(10),
    @link_compra NVARCHAR(2048), @agora_utc DATETIME2(3), @historico_id CHAR(36)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF EXISTS (SELECT 1 FROM [data].[t_materia_prima] WHERE nome_chave = @nome_chave)
            THROW 50001, N'MP_NOME_DUPLICADO', 1;
        INSERT INTO [data].[t_materia_prima] (id, nome, nome_chave, preco_pacote_centavos, qtd_pacote_milesimos,
                                              unidade, link_compra, ativo, versao, criado_em, atualizado_em)
        VALUES (@id, @nome, @nome_chave, @preco_pacote_centavos, @qtd_pacote_milesimos,
                @unidade, @link_compra, 1, 1, @agora_utc, @agora_utc);
        INSERT INTO [data].[t_materia_prima_preco_historico] (id, materia_prima_id, preco_pacote_centavos,
                                              qtd_pacote_milesimos, unidade, registrado_em, motivo)
        VALUES (@historico_id, @id, @preco_pacote_centavos, @qtd_pacote_milesimos, @unidade, @agora_utc, N'criacao');
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_materia_prima_atualizar]
    @id CHAR(36), @versao_esperada INT, @nome NVARCHAR(120), @nome_chave NVARCHAR(240),
    @preco_pacote_centavos BIGINT, @qtd_pacote_milesimos BIGINT, @unidade NVARCHAR(10),
    @link_compra NVARCHAR(2048), @agora_utc DATETIME2(3), @historico_id CHAR(36)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WITH (UPDLOCK, HOLDLOCK) WHERE id = @id)
            THROW 50002, N'MP_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WHERE id = @id AND ativo = 1)
            THROW 50003, N'MP_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WHERE id = @id AND versao = @versao_esperada)
            THROW 50004, N'MP_VERSAO_CONFLITO', 1;
        INSERT INTO [data].[t_materia_prima_preco_historico] (id, materia_prima_id, preco_pacote_centavos,
                                              qtd_pacote_milesimos, unidade, registrado_em, motivo)
        SELECT @historico_id, id, @preco_pacote_centavos, @qtd_pacote_milesimos, @unidade, @agora_utc, N'edicao'
        FROM [data].[t_materia_prima]
        WHERE id = @id AND (preco_pacote_centavos <> @preco_pacote_centavos
                            OR qtd_pacote_milesimos <> @qtd_pacote_milesimos OR unidade <> @unidade);
        UPDATE [data].[t_materia_prima]
           SET nome = @nome, nome_chave = @nome_chave, preco_pacote_centavos = @preco_pacote_centavos,
               qtd_pacote_milesimos = @qtd_pacote_milesimos, unidade = @unidade, link_compra = @link_compra,
               versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @id AND versao = @versao_esperada AND ativo = 1;
        IF @@ROWCOUNT <> 1 THROW 50004, N'MP_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_materia_prima_inativar]
    @id CHAR(36), @versao_esperada INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WITH (UPDLOCK, HOLDLOCK) WHERE id = @id)
            THROW 50002, N'MP_NAO_ENCONTRADO', 1;
        UPDATE [data].[t_materia_prima] SET ativo = 0, versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @id AND versao = @versao_esperada AND ativo = 1;
        IF @@ROWCOUNT <> 1 THROW 50004, N'MP_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
CREATE PROCEDURE [app].[usp_materia_prima_reativar]
    @id CHAR(36), @versao_esperada INT, @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON; SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_materia_prima] WITH (UPDLOCK, HOLDLOCK) WHERE id = @id)
            THROW 50002, N'MP_NAO_ENCONTRADO', 1;
        UPDATE [data].[t_materia_prima] SET ativo = 1, versao = versao + 1, atualizado_em = @agora_utc
         WHERE id = @id AND versao = @versao_esperada AND ativo = 0;
        IF @@ROWCOUNT <> 1 THROW 50004, N'MP_VERSAO_CONFLITO', 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
