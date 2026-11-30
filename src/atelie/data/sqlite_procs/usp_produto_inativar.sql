--@ proc usp_produto_inativar
--@ params id, versao_esperada, agora_utc
--@ exige PR_NAO_ENCONTRADO
SELECT 1 FROM t_produto WHERE id = :id;
--@ proibe PR_EM_USO
SELECT 1 FROM t_produto_componente c JOIN t_produto k ON k.id = c.produto_id
 WHERE c.produto_componente_id = :id AND k.ativo = 1;
--@ afeta 1 PR_VERSAO_CONFLITO
UPDATE t_produto SET ativo = 0, versao = versao + 1, atualizado_em = :agora_utc
 WHERE id = :id AND versao = :versao_esperada AND ativo = 1;
