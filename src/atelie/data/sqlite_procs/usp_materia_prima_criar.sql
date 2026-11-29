--@ proc usp_materia_prima_criar
--@ params id, nome, nome_chave, preco_pacote_centavos, qtd_pacote_milesimos, unidade, link_compra, agora_utc, historico_id
INSERT INTO t_materia_prima (id, nome, nome_chave, preco_pacote_centavos, qtd_pacote_milesimos,
                             unidade, link_compra, ativo, versao, criado_em, atualizado_em)
VALUES (:id, :nome, :nome_chave, :preco_pacote_centavos, :qtd_pacote_milesimos,
        :unidade, :link_compra, 1, 1, :agora_utc, :agora_utc);
INSERT INTO t_materia_prima_preco_historico (id, materia_prima_id, preco_pacote_centavos,
                             qtd_pacote_milesimos, unidade, registrado_em, motivo)
VALUES (:historico_id, :id, :preco_pacote_centavos, :qtd_pacote_milesimos, :unidade, :agora_utc, 'criacao');
