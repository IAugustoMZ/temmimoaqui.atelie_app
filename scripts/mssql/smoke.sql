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
REVERT;
PRINT 'SMOKE MSSQL OK';
GO
