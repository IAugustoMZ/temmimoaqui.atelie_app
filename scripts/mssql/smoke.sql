SET NOCOUNT ON;
CREATE USER app_user WITHOUT LOGIN; ALTER ROLE app_role ADD MEMBER app_user;
GO
EXECUTE AS USER = 'app_user';
DECLARE @ok INT = 0;
-- 1) criar + ler pela view
EXEC app.usp_materia_prima_criar '11111111-1111-1111-1111-111111111111', N'Cera de Coco', N'cera de coco', 4790, 1000, N'kg', NULL, '2026-11-29 10:00:00', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa';
IF (SELECT COUNT(*) FROM app.v_materia_prima) <> 1 THROW 60001, 'FALHA: view nao viu a linha', 1;
-- 2) duplicado
BEGIN TRY EXEC app.usp_materia_prima_criar '22222222-2222-2222-2222-222222222222', N'CERA DE COCO', N'cera de coco', 1, 1, N'kg', NULL, '2026-11-29 10:00:00', 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb'; THROW 60002, 'FALHA: duplicado aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'MP_NOME_DUPLICADO' THROW; END CATCH
-- 3) atualizar com versao velha -> conflito, nada muda
EXEC app.usp_materia_prima_atualizar '11111111-1111-1111-1111-111111111111', 1, N'Cera de Coco', N'cera de coco', 5200, 1000, N'kg', NULL, '2026-11-29 11:00:00', 'cccccccc-cccc-cccc-cccc-cccccccccccc';
BEGIN TRY EXEC app.usp_materia_prima_atualizar '11111111-1111-1111-1111-111111111111', 1, N'Cera', N'cera', 9999, 1000, N'kg', NULL, '2026-11-29 12:00:00', 'dddddddd-dddd-dddd-dddd-dddddddddddd'; THROW 60003, 'FALHA: conflito aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'MP_VERSAO_CONFLITO' THROW; END CATCH
IF (SELECT preco_pacote_centavos FROM app.v_materia_prima) <> 5200 THROW 60004, 'FALHA: conflito alterou dados', 1;
IF (SELECT COUNT(*) FROM app.v_materia_prima_preco_historico) <> 2 THROW 60005, 'FALHA: historico', 1;
-- 4) acesso direto às tabelas e DDL devem ser NEGADOS
BEGIN TRY SELECT * FROM data.t_materia_prima; THROW 60006, 'FALHA: SELECT direto permitido', 1; END TRY
BEGIN CATCH IF ERROR_NUMBER() NOT IN (229, 230) THROW; END CATCH
BEGIN TRY DELETE FROM data.t_materia_prima; THROW 60007, 'FALHA: DELETE direto permitido', 1; END TRY
BEGIN CATCH IF ERROR_NUMBER() NOT IN (229, 230) THROW; END CATCH
BEGIN TRY CREATE TABLE dbo.x (a INT); THROW 60008, 'FALHA: DDL permitido', 1; END TRY
BEGIN CATCH IF ERROR_NUMBER() NOT IN (262, 2760) THROW; END CATCH
-- 5) produtos, receitas, ciclo e uso
EXEC app.usp_produto_criar '33333333-3333-3333-3333-333333333333', N'Vela', N'vela', N'base', 2000, 2300, '2026-11-29 13:00:00';
EXEC app.usp_produto_criar '44444444-4444-4444-4444-444444444444', N'Kit A', N'kit a', N'kit', 2000, 2000, '2026-11-29 13:00:00';
EXEC app.usp_produto_criar '55555555-5555-5555-5555-555555555555', N'Kit B', N'kit b', N'kit', 2000, 2000, '2026-11-29 13:00:00';
BEGIN TRY EXEC app.usp_produto_criar '66666666-6666-6666-6666-666666666666', N'VELA', N'vela', N'base', 1, 1, '2026-11-29 13:00:00'; THROW 60009, 'FALHA: produto duplicado aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'PR_NOME_DUPLICADO' THROW; END CATCH
EXEC app.usp_produto_componente_adicionar 'a1a1a1a1-a1a1-a1a1-a1a1-a1a1a1a1a1a1', '33333333-3333-3333-3333-333333333333', 1, '11111111-1111-1111-1111-111111111111', NULL, 33, '2026-11-29 13:01:00';
IF (SELECT versao FROM app.v_produto WHERE id = '33333333-3333-3333-3333-333333333333') <> 2 THROW 60010, 'FALHA: versao do produto nao subiu', 1;
IF (SELECT COUNT(*) FROM app.v_produto_componente WHERE produto_id = '33333333-3333-3333-3333-333333333333') <> 1 THROW 60011, 'FALHA: view de componente', 1;
BEGIN TRY EXEC app.usp_produto_componente_adicionar 'a2a2a2a2-a2a2-a2a2-a2a2-a2a2a2a2a2a2', '33333333-3333-3333-3333-333333333333', 2, '11111111-1111-1111-1111-111111111111', NULL, 1000, '2026-11-29 13:02:00'; THROW 60012, 'FALHA: componente repetido aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'PR_COMPONENTE_DUPLICADO' THROW; END CATCH
BEGIN TRY EXEC app.usp_produto_componente_adicionar 'a3a3a3a3-a3a3-a3a3-a3a3-a3a3a3a3a3a3', '33333333-3333-3333-3333-333333333333', 2, NULL, '44444444-4444-4444-4444-444444444444', 1000, '2026-11-29 13:02:00'; THROW 60013, 'FALHA: produto dentro de produto-base aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'PR_BASE_SO_MATERIA' THROW; END CATCH
EXEC app.usp_produto_componente_adicionar 'a4a4a4a4-a4a4-a4a4-a4a4-a4a4a4a4a4a4', '55555555-5555-5555-5555-555555555555', 1, NULL, '44444444-4444-4444-4444-444444444444', 1000, '2026-11-29 13:03:00';
BEGIN TRY EXEC app.usp_produto_componente_adicionar 'a5a5a5a5-a5a5-a5a5-a5a5-a5a5a5a5a5a5', '44444444-4444-4444-4444-444444444444', 1, NULL, '55555555-5555-5555-5555-555555555555', 1000, '2026-11-29 13:04:00'; THROW 60014, 'FALHA: ciclo aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'PR_CICLO' THROW; END CATCH
BEGIN TRY EXEC app.usp_produto_inativar '44444444-4444-4444-4444-444444444444', 1, '2026-11-29 13:05:00'; THROW 60015, 'FALHA: inativou produto em uso', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'PR_EM_USO' THROW; END CATCH
EXEC app.usp_produto_embalagem_adicionar 'b1b1b1b1-b1b1-b1b1-b1b1-b1b1b1b1b1b1', '33333333-3333-3333-3333-333333333333', 2, N'individual', '11111111-1111-1111-1111-111111111111', 1000, '2026-11-29 13:06:00';
EXEC app.usp_configuracao_definir N'arredondamento_centavos', 100;
IF (SELECT valor_inteiro FROM app.v_configuracao WHERE chave = N'arredondamento_centavos') <> 100 THROW 60016, 'FALHA: configuracao', 1;
BEGIN TRY EXEC app.usp_configuracao_definir N'arredondamento_centavos', 0; THROW 60017, 'FALHA: arredondamento zero aceito', 1; END TRY
BEGIN CATCH IF ERROR_MESSAGE() <> 'PR_DADOS_INVALIDOS' THROW; END CATCH
BEGIN TRY SELECT * FROM data.t_produto; THROW 60018, 'FALHA: SELECT direto em produto permitido', 1; END TRY
BEGIN CATCH IF ERROR_NUMBER() NOT IN (229, 230) THROW; END CATCH
REVERT;
PRINT 'SMOKE MSSQL OK';
GO
