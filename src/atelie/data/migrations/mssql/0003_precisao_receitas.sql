-- O contrato SQL passa a representar quantidades em décimos de milésimo.
UPDATE [data].[t_produto_componente] SET qtd_milesimos = qtd_milesimos * 10;
UPDATE [data].[t_produto_embalagem] SET qtd_milesimos = qtd_milesimos * 10;
GO
