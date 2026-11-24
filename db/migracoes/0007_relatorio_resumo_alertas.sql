-- 0007 — Total de alertas abertos por empresa/área/setor (a vw_alertas_abertos é fina demais para um total:
-- somar grupos protegidos daria "menos de 5" mesmo com dezenas de alertas).

CREATE VIEW relatorio.vw_alertas_resumo AS
WITH base AS (
  SELECT al.id_alerta, COALESCE(al.id_setor, c.id_setor) AS setor_ref
  FROM apoio.alerta al LEFT JOIN cadastro.colaborador c USING (id_colaborador)
  WHERE al.status IN ('ABERTO', 'EM_ANALISE')
), bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         a.id_area, a.nome AS area, s.id_setor, s.nome AS setor, count(*) AS total
  FROM base b LEFT JOIN cadastro.setor s ON s.id_setor = b.setor_ref LEFT JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS ((), (a.id_area, a.nome), (a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, id_area, area, id_setor, setor, relatorio.protege(total) AS total, relatorio.exibe(total) AS total_exib FROM bruto;
COMMENT ON VIEW relatorio.vw_alertas_resumo IS 'Total de alertas abertos ou em análise por empresa, área e setor.';
