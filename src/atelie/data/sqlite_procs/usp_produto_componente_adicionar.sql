--@ proc usp_produto_componente_adicionar
--@ params id, produto_id, versao_esperada, materia_prima_id, produto_componente_id, qtd_milesimos, agora_utc
--@ exige PR_NAO_ENCONTRADO
SELECT 1 FROM t_produto WHERE id = :produto_id;
--@ exige PR_INATIVO
SELECT 1 FROM t_produto WHERE id = :produto_id AND ativo = 1;
--@ exige PR_VERSAO_CONFLITO
SELECT 1 FROM t_produto WHERE id = :produto_id AND versao = :versao_esperada;
--@ proibe PR_BASE_SO_MATERIA
SELECT 1 FROM t_produto WHERE id = :produto_id AND tipo = 'base' AND :produto_componente_id IS NOT NULL;
--@ exige PR_COMPONENTE_INVALIDO
SELECT 1 WHERE (:materia_prima_id IS NULL OR EXISTS (SELECT 1 FROM t_materia_prima WHERE id = :materia_prima_id AND ativo = 1))
           AND (:produto_componente_id IS NULL OR EXISTS (SELECT 1 FROM t_produto WHERE id = :produto_componente_id AND ativo = 1));
--@ proibe PR_CICLO
WITH RECURSIVE descendentes (id) AS (
    SELECT :produto_componente_id
    UNION
    SELECT c.produto_componente_id FROM t_produto_componente c JOIN descendentes d ON c.produto_id = d.id
     WHERE c.produto_componente_id IS NOT NULL)
SELECT 1 FROM descendentes WHERE id = :produto_id;
INSERT INTO t_produto_componente (id, produto_id, materia_prima_id, produto_componente_id, qtd_milesimos)
VALUES (:id, :produto_id, :materia_prima_id, :produto_componente_id, :qtd_milesimos);
--@ afeta 1 PR_VERSAO_CONFLITO
UPDATE t_produto SET versao = versao + 1, atualizado_em = :agora_utc WHERE id = :produto_id AND versao = :versao_esperada;
