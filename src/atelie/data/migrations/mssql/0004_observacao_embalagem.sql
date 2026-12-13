ALTER TABLE [data].[t_produto_embalagem] ADD observacao NVARCHAR(MAX) NOT NULL CONSTRAINT df_embalagem_observacao DEFAULT N'';
GO
CREATE PROCEDURE [app].[usp_produto_embalagem_observacao]
    @id CHAR(36), @produto_id CHAR(36), @versao_esperada INT,
    @observacao NVARCHAR(MAX), @agora_utc DATETIME2(3)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id=@produto_id) THROW 50001, 'PR_NAO_ENCONTRADO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id=@produto_id AND ativo=1) THROW 50001, 'PR_INATIVO', 1;
        IF NOT EXISTS (SELECT 1 FROM [data].[t_produto] WHERE id=@produto_id AND versao=@versao_esperada) THROW 50001, 'PR_VERSAO_CONFLITO', 1;
        UPDATE [data].[t_produto_embalagem] SET observacao=@observacao WHERE id=@id AND produto_id=@produto_id;
        IF @@ROWCOUNT <> 1 THROW 50001, 'PR_LINHA_NAO_ENCONTRADA', 1;
        UPDATE [data].[t_produto] SET versao=versao+1, atualizado_em=@agora_utc WHERE id=@produto_id AND versao=@versao_esperada;
        IF @@ROWCOUNT <> 1 THROW 50001, 'PR_VERSAO_CONFLITO', 1;
        COMMIT;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK;
        THROW;
    END CATCH
END;
GO
ALTER VIEW [app].[v_produto_embalagem] AS
    SELECT e.id, e.produto_id, e.apresentacao, e.materia_prima_id, e.qtd_milesimos,
           m.nome AS nome_material, m.unidade, m.preco_pacote_centavos, m.qtd_pacote_milesimos,
           m.ativo AS material_ativo, e.observacao
    FROM [data].[t_produto_embalagem] e JOIN [data].[t_materia_prima] m ON m.id = e.materia_prima_id;
GO
