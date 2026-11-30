--@ proc usp_produto_reativar
--@ params id, versao_esperada, agora_utc
--@ exige PR_NAO_ENCONTRADO
SELECT 1 FROM t_produto WHERE id = :id;
--@ afeta 1 PR_VERSAO_CONFLITO
UPDATE t_produto SET ativo = 1, versao = versao + 1, atualizado_em = :agora_utc
 WHERE id = :id AND versao = :versao_esperada AND ativo = 0;
