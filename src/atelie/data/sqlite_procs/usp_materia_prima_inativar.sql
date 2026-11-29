--@ proc usp_materia_prima_inativar
--@ params id, versao_esperada, agora_utc
--@ exige MP_NAO_ENCONTRADO
SELECT 1 FROM t_materia_prima WHERE id = :id;
--@ afeta 1 MP_VERSAO_CONFLITO
UPDATE t_materia_prima SET ativo = 0, versao = versao + 1, atualizado_em = :agora_utc
 WHERE id = :id AND versao = :versao_esperada AND ativo = 1;
