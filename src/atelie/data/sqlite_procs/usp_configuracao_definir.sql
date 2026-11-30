--@ proc usp_configuracao_definir
--@ params chave, valor_inteiro
--@ afeta 1 PR_DADOS_INVALIDOS
UPDATE t_configuracao SET valor_inteiro = :valor_inteiro WHERE chave = :chave AND :valor_inteiro > 0;
