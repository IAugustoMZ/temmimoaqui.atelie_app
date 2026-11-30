--@ proc usp_produto_componente_alterar
--@ params id, produto_id, versao_esperada, qtd_milesimos, agora_utc
--@ exige PR_NAO_ENCONTRADO
SELECT 1 FROM t_produto WHERE id = :produto_id;
--@ exige PR_INATIVO
SELECT 1 FROM t_produto WHERE id = :produto_id AND ativo = 1;
--@ exige PR_VERSAO_CONFLITO
SELECT 1 FROM t_produto WHERE id = :produto_id AND versao = :versao_esperada;
--@ afeta 1 PR_LINHA_NAO_ENCONTRADA
UPDATE t_produto_componente SET qtd_milesimos = :qtd_milesimos WHERE id = :id AND produto_id = :produto_id;
--@ afeta 1 PR_VERSAO_CONFLITO
UPDATE t_produto SET versao = versao + 1, atualizado_em = :agora_utc WHERE id = :produto_id AND versao = :versao_esperada;
