--@ proc usp_materia_prima_atualizar
--@ params id, versao_esperada, nome, nome_chave, preco_pacote_centavos, qtd_pacote_milesimos, unidade, link_compra, agora_utc, historico_id
--@ exige MP_NAO_ENCONTRADO
SELECT 1 FROM t_materia_prima WHERE id = :id;
--@ exige MP_INATIVO
SELECT 1 FROM t_materia_prima WHERE id = :id AND ativo = 1;
--@ exige MP_VERSAO_CONFLITO
SELECT 1 FROM t_materia_prima WHERE id = :id AND versao = :versao_esperada;
INSERT INTO t_materia_prima_preco_historico (id, materia_prima_id, preco_pacote_centavos,
                             qtd_pacote_milesimos, unidade, registrado_em, motivo)
SELECT :historico_id, id, :preco_pacote_centavos, :qtd_pacote_milesimos, :unidade, :agora_utc, 'edicao'
FROM t_materia_prima
WHERE id = :id AND (preco_pacote_centavos <> :preco_pacote_centavos
                    OR qtd_pacote_milesimos <> :qtd_pacote_milesimos OR unidade <> :unidade);
--@ afeta 1 MP_VERSAO_CONFLITO
UPDATE t_materia_prima
   SET nome = :nome, nome_chave = :nome_chave, preco_pacote_centavos = :preco_pacote_centavos,
       qtd_pacote_milesimos = :qtd_pacote_milesimos, unidade = :unidade, link_compra = :link_compra,
       versao = versao + 1, atualizado_em = :agora_utc
 WHERE id = :id AND versao = :versao_esperada AND ativo = 1;
