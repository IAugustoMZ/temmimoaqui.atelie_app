-- As quantidades de receitas e embalagens passam de milésimos a décimos de milésimo.
-- Os nomes de colunas e parâmetros permanecem para compatibilidade do contrato SQL.
UPDATE t_produto_componente SET qtd_milesimos = qtd_milesimos * 10;
UPDATE t_produto_embalagem SET qtd_milesimos = qtd_milesimos * 10;
