--@ proc usp_produto_embalagem_adicionar
--@ params id, produto_id, versao_esperada, apresentacao, materia_prima_id, qtd_milesimos, agora_utc
--@ exige PR_NAO_ENCONTRADO
SELECT 1 FROM t_produto WHERE id = :produto_id;
--@ exige PR_INATIVO
SELECT 1 FROM t_produto WHERE id = :produto_id AND ativo = 1;
--@ exige PR_VERSAO_CONFLITO
SELECT 1 FROM t_produto WHERE id = :produto_id AND versao = :versao_esperada;
--@ exige PR_COMPONENTE_INVALIDO
SELECT 1 FROM t_materia_prima WHERE id = :materia_prima_id AND ativo = 1;
INSERT INTO t_produto_embalagem (id, produto_id, apresentacao, materia_prima_id, qtd_milesimos)
VALUES (:id, :produto_id, :apresentacao, :materia_prima_id, :qtd_milesimos);
--@ afeta 1 PR_VERSAO_CONFLITO
UPDATE t_produto SET versao = versao + 1, atualizado_em = :agora_utc WHERE id = :produto_id AND versao = :versao_esperada;
