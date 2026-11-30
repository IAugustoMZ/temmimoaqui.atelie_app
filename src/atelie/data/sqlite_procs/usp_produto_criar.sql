--@ proc usp_produto_criar
--@ params id, nome, nome_chave, tipo, indiretos_bp, lucro_bp, agora_utc
INSERT INTO t_produto (id, nome, nome_chave, tipo, indiretos_bp, lucro_bp, ativo, versao, criado_em, atualizado_em)
VALUES (:id, :nome, :nome_chave, :tipo, :indiretos_bp, :lucro_bp, 1, 1, :agora_utc, :agora_utc);
