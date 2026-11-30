--@ proc usp_produto_atualizar
--@ params id, versao_esperada, nome, nome_chave, tipo, indiretos_bp, lucro_bp, agora_utc
--@ exige PR_NAO_ENCONTRADO
SELECT 1 FROM t_produto WHERE id = :id;
--@ exige PR_INATIVO
SELECT 1 FROM t_produto WHERE id = :id AND ativo = 1;
--@ exige PR_VERSAO_CONFLITO
SELECT 1 FROM t_produto WHERE id = :id AND versao = :versao_esperada;
--@ proibe PR_TIPO_COM_PRODUTOS
SELECT 1 FROM t_produto_componente WHERE produto_id = :id AND produto_componente_id IS NOT NULL AND :tipo = 'base';
--@ afeta 1 PR_VERSAO_CONFLITO
UPDATE t_produto
   SET nome = :nome, nome_chave = :nome_chave, tipo = :tipo, indiretos_bp = :indiretos_bp, lucro_bp = :lucro_bp,
       versao = versao + 1, atualizado_em = :agora_utc
 WHERE id = :id AND versao = :versao_esperada AND ativo = 1;
