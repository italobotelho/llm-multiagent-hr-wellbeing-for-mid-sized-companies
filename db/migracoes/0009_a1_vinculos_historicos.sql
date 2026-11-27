-- Vincula somente casos históricos cujo número, titular, tipo, período e
-- situação coincidem com um único registro existente de afastamento.
WITH candidatos AS (
  SELECT a.id_atestado, k.id_caso, count(*) OVER (PARTITION BY a.id_atestado) AS ocorrencias
  FROM afastamento.atestado a
  JOIN orquestracao.caso k ON k.id_atestado = a.id_atestado
    AND k.id_colaborador = a.id_colaborador
    AND k.dados_atestado->>'tipo' = a.tipo
    AND k.dados_atestado->>'inicio' = to_char(a.inicio, 'YYYY-MM-DD')
    AND k.dados_atestado->>'fim' = to_char(a.fim, 'YYYY-MM-DD')
    AND k.situacao_validacao = a.situacao_validacao
  WHERE a.id_caso_a0 IS NULL
)
UPDATE afastamento.atestado a
SET id_caso_a0 = candidatos.id_caso
FROM candidatos
WHERE a.id_atestado = candidatos.id_atestado AND candidatos.ocorrencias = 1;
