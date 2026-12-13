ALTER TABLE t_produto_embalagem ADD COLUMN observacao TEXT NOT NULL DEFAULT '';
DROP VIEW v_produto_embalagem;
CREATE VIEW v_produto_embalagem AS
    SELECT e.id, e.produto_id, e.apresentacao, e.materia_prima_id, e.qtd_milesimos,
           m.nome AS nome_material, m.unidade, m.preco_pacote_centavos, m.qtd_pacote_milesimos,
           m.ativo AS material_ativo, e.observacao
    FROM t_produto_embalagem e JOIN t_materia_prima m ON m.id = e.materia_prima_id;
