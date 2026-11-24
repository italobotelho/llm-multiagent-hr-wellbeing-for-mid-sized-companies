-- 0006 — Schema relatorio: só visões, com grupo mínimo (seção 6.2).
--
-- Convenção: toda contagem de pessoas ou registros sai em duas colunas:
--   <x>       bigint — NULL quando o grupo tem menos que grupo_minimo_agregado (padrão 5) e mais que 0
--   <x>_exib  text   — o número, ou "menos de 5"
-- As visões usam GROUPING SETS com a coluna `nivel` ('EMPRESA', 'AREA', 'SETOR') para que o
-- dashboard filtre por área ou setor sem somar grupos protegidos (o que daria total errado).
-- Nenhuma visão expõe CPF, senha, documento ou nome de colaborador.

CREATE OR REPLACE FUNCTION relatorio.grupo_minimo() RETURNS integer
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, cadastro AS $$
  SELECT COALESCE((SELECT valor::integer FROM cadastro.parametro_sistema WHERE chave = 'grupo_minimo_agregado'), 5)
$$;
COMMENT ON FUNCTION relatorio.grupo_minimo() IS 'Tamanho mínimo de grupo nos agregados (parâmetro grupo_minimo_agregado).';

CREATE OR REPLACE FUNCTION relatorio.protege(n numeric) RETURNS bigint
LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN n > 0 AND n < relatorio.grupo_minimo() THEN NULL ELSE n::bigint END
$$;

CREATE OR REPLACE FUNCTION relatorio.exibe(n numeric) RETURNS text
LANGUAGE sql STABLE AS $$
  SELECT CASE WHEN n > 0 AND n < relatorio.grupo_minimo() THEN 'menos de ' || relatorio.grupo_minimo() ELSE n::bigint::text END
$$;

CREATE OR REPLACE FUNCTION relatorio.dias_uteis(inicio date, fim date) RETURNS integer
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, cadastro AS $$
  SELECT count(*)::integer FROM generate_series(inicio, fim, interval '1 day') d
  WHERE extract(isodow FROM d) < 6 AND NOT EXISTS (SELECT 1 FROM cadastro.feriado f WHERE f.data = d::date)
$$;
COMMENT ON FUNCTION relatorio.dias_uteis(date, date) IS 'Dias úteis (seg–sex, sem feriados) entre duas datas, inclusive.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_situacao_colaborador AS
WITH base AS (
  SELECT c.id_colaborador, s.id_setor, s.nome AS setor, a.id_area, a.nome AS area,
         EXISTS (SELECT 1 FROM afastamento.atestado t WHERE t.id_colaborador = c.id_colaborador
                   AND public.hoje_sistema() BETWEEN t.inicio AND t.fim
                   AND t.situacao_validacao NOT IN ('REJEITADO')) AS afastado,
         EXISTS (SELECT 1 FROM cadastro.ferias f WHERE f.id_colaborador = c.id_colaborador
                   AND public.hoje_sistema() BETWEEN f.inicio AND f.fim AND f.situacao <> 'CANCELADA') AS em_ferias
  FROM cadastro.colaborador c
  JOIN cadastro.setor s USING (id_setor)
  JOIN cadastro.area a USING (id_area)
  WHERE c.situacao = 'ATIVO'
), bruto AS (
  SELECT CASE WHEN GROUPING(id_setor) = 0 THEN 'SETOR' WHEN GROUPING(id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         id_area, area, id_setor, setor,
         count(*) AS ativos,
         count(*) FILTER (WHERE afastado) AS afastados_hoje,
         count(*) FILTER (WHERE em_ferias) AS ferias_hoje
  FROM base
  GROUP BY GROUPING SETS ((), (id_area, area), (id_area, area, id_setor, setor))
)
SELECT nivel, id_area, area, id_setor, setor,
       relatorio.protege(ativos) AS ativos, relatorio.exibe(ativos) AS ativos_exib,
       relatorio.protege(afastados_hoje) AS afastados_hoje, relatorio.exibe(afastados_hoje) AS afastados_hoje_exib,
       relatorio.protege(ferias_hoje) AS ferias_hoje, relatorio.exibe(ferias_hoje) AS ferias_hoje_exib
FROM bruto;
COMMENT ON VIEW relatorio.vw_situacao_colaborador IS 'Ativos, afastados hoje e de férias hoje, por empresa, área e setor.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_absenteismo_mensal AS
WITH meses AS (
  SELECT generate_series(date_trunc('month', public.hoje_sistema()) - interval '17 months',
                         date_trunc('month', public.hoje_sistema()), interval '1 month')::date AS competencia
), mes AS (
  SELECT competencia, (competencia + interval '1 month - 1 day')::date AS fim_mes,
         relatorio.dias_uteis(competencia, (competencia + interval '1 month - 1 day')::date) AS dias_uteis
  FROM meses
), quadro AS (  -- colaboradores com vínculo em algum dia do mês
  SELECT m.competencia, c.id_colaborador, c.id_setor
  FROM mes m JOIN cadastro.colaborador c
    ON c.data_admissao <= m.fim_mes AND (c.data_desligamento IS NULL OR c.data_desligamento >= m.competencia)
), perdidos AS (  -- dias úteis de atestado (não rejeitado) dentro de cada mês
  SELECT date_trunc('month', d)::date AS competencia, t.id_colaborador, count(*) AS dias, count(DISTINCT t.id_atestado) AS atestados
  FROM afastamento.atestado t
  CROSS JOIN LATERAL generate_series(t.inicio, t.fim, interval '1 day') d
  WHERE t.situacao_validacao <> 'REJEITADO' AND extract(isodow FROM d) < 6
    AND NOT EXISTS (SELECT 1 FROM cadastro.feriado f WHERE f.data = d::date)
  GROUP BY 1, 2
), bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         q.competencia, a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(DISTINCT q.id_colaborador) AS colaboradores,
         max(m.dias_uteis) AS dias_uteis,
         COALESCE(sum(p.dias), 0) AS dias_perdidos,
         COALESCE(sum(p.atestados), 0) AS atestados
  FROM quadro q
  JOIN mes m USING (competencia)
  JOIN cadastro.setor s ON s.id_setor = q.id_setor
  JOIN cadastro.area a ON a.id_area = s.id_area
  LEFT JOIN perdidos p ON p.competencia = q.competencia AND p.id_colaborador = q.id_colaborador
  GROUP BY GROUPING SETS ((q.competencia), (q.competencia, a.id_area, a.nome),
                          (q.competencia, a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, competencia, id_area, area, id_setor, setor,
       relatorio.protege(colaboradores) AS colaboradores, dias_uteis,
       CASE WHEN relatorio.protege(colaboradores) IS NULL THEN NULL ELSE dias_perdidos END AS dias_perdidos,
       CASE WHEN relatorio.protege(colaboradores) IS NULL OR colaboradores * dias_uteis = 0 THEN NULL
            ELSE round(100.0 * dias_perdidos / (colaboradores * dias_uteis), 2) END AS absenteismo_pct,
       relatorio.protege(atestados) AS atestados, relatorio.exibe(atestados) AS atestados_exib
FROM bruto;
COMMENT ON VIEW relatorio.vw_absenteismo_mensal IS 'Absenteísmo (% de dias úteis perdidos por atestado) nos últimos 18 meses, por empresa, área e setor.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_atestados_status AS
WITH bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         date_trunc('month', t.inicio)::date AS competencia, t.tipo, t.situacao_validacao, t.origem_registro,
         a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(*) AS total, sum(t.dias) AS dias
  FROM afastamento.atestado t
  JOIN cadastro.colaborador c USING (id_colaborador)
  JOIN cadastro.setor s ON s.id_setor = c.id_setor
  JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS (
    (date_trunc('month', t.inicio), t.tipo, t.situacao_validacao, t.origem_registro),
    (date_trunc('month', t.inicio), t.tipo, t.situacao_validacao, t.origem_registro, a.id_area, a.nome),
    (date_trunc('month', t.inicio), t.tipo, t.situacao_validacao, t.origem_registro, a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, competencia, tipo, situacao_validacao, origem_registro, id_area, area, id_setor, setor,
       relatorio.protege(total) AS total, relatorio.exibe(total) AS total_exib,
       CASE WHEN relatorio.protege(total) IS NULL THEN NULL ELSE dias END AS dias
FROM bruto;
COMMENT ON VIEW relatorio.vw_atestados_status IS 'Atestados por mês de início, tipo, situação de validação e origem.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_casos_estado AS
WITH bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         k.estado, a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(*) AS total,
         count(*) FILTER (WHERE k.aberto_em::date = public.hoje_sistema()) AS abertos_hoje
  FROM orquestracao.caso k
  JOIN cadastro.colaborador c USING (id_colaborador)
  JOIN cadastro.setor s ON s.id_setor = c.id_setor
  JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS ((k.estado), (k.estado, a.id_area, a.nome), (k.estado, a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, estado, id_area, area, id_setor, setor,
       relatorio.protege(total) AS total, relatorio.exibe(total) AS total_exib,
       relatorio.protege(abertos_hoje) AS abertos_hoje
FROM bruto;
COMMENT ON VIEW relatorio.vw_casos_estado IS 'Casos de atestado por estado.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_alertas_abertos AS
WITH base AS (
  SELECT al.*, COALESCE(al.id_setor, c.id_setor) AS setor_ref
  FROM apoio.alerta al LEFT JOIN cadastro.colaborador c USING (id_colaborador)
  WHERE al.status IN ('ABERTO', 'EM_ANALISE')
), bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         b.codigo, b.prioridade, b.destino, a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(*) AS total, min(b.criado_em) AS mais_antigo
  FROM base b
  LEFT JOIN cadastro.setor s ON s.id_setor = b.setor_ref
  LEFT JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS ((b.codigo, b.prioridade, b.destino), (b.codigo, b.prioridade, b.destino, a.id_area, a.nome),
                          (b.codigo, b.prioridade, b.destino, a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, codigo, prioridade, destino, id_area, area, id_setor, setor,
       relatorio.protege(total) AS total, relatorio.exibe(total) AS total_exib, mais_antigo
FROM bruto;
COMMENT ON VIEW relatorio.vw_alertas_abertos IS 'Alertas abertos ou em análise por regra (A3.x), prioridade e destino.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_ferias_proximas AS
WITH meses AS (
  SELECT generate_series(date_trunc('month', public.hoje_sistema()),
                         date_trunc('month', public.hoje_sistema()) + interval '2 months', interval '1 month')::date AS mes
), base AS (
  SELECT m.mes, c.id_colaborador, c.id_setor,
         EXISTS (SELECT 1 FROM cadastro.ferias f WHERE f.id_colaborador = c.id_colaborador AND f.situacao <> 'CANCELADA'
                   AND f.inicio <= (m.mes + interval '1 month - 1 day')::date AND f.fim >= m.mes) AS em_ferias
  FROM meses m CROSS JOIN cadastro.colaborador c WHERE c.situacao = 'ATIVO'
), bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         b.mes, a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(*) AS ativos, count(*) FILTER (WHERE b.em_ferias) AS em_ferias
  FROM base b JOIN cadastro.setor s ON s.id_setor = b.id_setor JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS ((b.mes), (b.mes, a.id_area, a.nome), (b.mes, a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, mes, id_area, area, id_setor, setor,
       relatorio.protege(ativos) AS ativos,
       relatorio.protege(em_ferias) AS em_ferias, relatorio.exibe(em_ferias) AS em_ferias_exib,
       CASE WHEN relatorio.protege(em_ferias) IS NULL OR ativos = 0 THEN NULL
            ELSE round(100.0 * em_ferias / ativos, 1) END AS pct_em_ferias
FROM bruto;
COMMENT ON VIEW relatorio.vw_ferias_proximas IS 'Colaboradores com férias no mês atual e nos dois seguintes.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_sst_pendencias AS
WITH ult_exame AS (
  SELECT DISTINCT ON (id_colaborador) id_colaborador, data_vencimento
  FROM cadastro.exame_colaborador WHERE tipo IN ('ADMISSIONAL', 'PERIODICO', 'RETORNO_TRABALHO', 'MUDANCA_RISCO')
  ORDER BY id_colaborador, data_realizacao DESC
), trein AS (  -- treinamento obrigatório do cargo sem realização válida
  SELECT c.id_colaborador, count(*) AS vencidos
  FROM cadastro.colaborador c
  JOIN cadastro.cargo_treinamento ct ON ct.id_cargo = c.id_cargo
  WHERE NOT EXISTS (SELECT 1 FROM cadastro.colaborador_treinamento x
                    WHERE x.id_colaborador = c.id_colaborador AND x.id_treinamento = ct.id_treinamento
                      AND (x.data_vencimento IS NULL OR x.data_vencimento >= public.hoje_sistema()))
  GROUP BY 1
), epi AS (  -- EPI obrigatório do cargo nunca entregue ou com troca vencida
  SELECT c.id_colaborador,
         count(*) FILTER (WHERE u.ultima_troca IS NULL) AS nunca,
         count(*) FILTER (WHERE u.ultima_troca < public.hoje_sistema()) AS vencida
  FROM cadastro.colaborador c
  JOIN cadastro.cargo_epi ce ON ce.id_cargo = c.id_cargo
  LEFT JOIN LATERAL (SELECT max(e.data_troca_prevista) AS ultima_troca FROM apoio.entrega_epi e
                     WHERE e.id_colaborador = c.id_colaborador AND e.id_epi = ce.id_epi) u ON true
  GROUP BY 1
), base AS (
  SELECT c.id_colaborador, c.id_setor,
         (ue.data_vencimento < public.hoje_sistema()) AS exame_vencido,
         (ue.data_vencimento BETWEEN public.hoje_sistema() AND public.hoje_sistema() + 30) AS exame_vencendo,
         COALESCE(t.vencidos, 0) > 0 AS treinamento_pendente,
         COALESCE(e.nunca, 0) > 0 AS epi_nunca_entregue,
         COALESCE(e.vencida, 0) > 0 AS epi_troca_vencida
  FROM cadastro.colaborador c
  LEFT JOIN ult_exame ue USING (id_colaborador)
  LEFT JOIN trein t USING (id_colaborador)
  LEFT JOIN epi e USING (id_colaborador)
  WHERE c.situacao = 'ATIVO'
), bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(*) FILTER (WHERE exame_vencido) AS exames_vencidos,
         count(*) FILTER (WHERE exame_vencendo) AS exames_vencendo_30d,
         count(*) FILTER (WHERE treinamento_pendente) AS treinamentos_pendentes,
         count(*) FILTER (WHERE epi_nunca_entregue) AS epi_nunca_entregue,
         count(*) FILTER (WHERE epi_troca_vencida) AS epi_troca_vencida
  FROM base b JOIN cadastro.setor s ON s.id_setor = b.id_setor JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS ((), (a.id_area, a.nome), (a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, id_area, area, id_setor, setor,
       relatorio.protege(exames_vencidos) AS exames_vencidos, relatorio.exibe(exames_vencidos) AS exames_vencidos_exib,
       relatorio.protege(exames_vencendo_30d) AS exames_vencendo_30d, relatorio.exibe(exames_vencendo_30d) AS exames_vencendo_30d_exib,
       relatorio.protege(treinamentos_pendentes) AS treinamentos_pendentes, relatorio.exibe(treinamentos_pendentes) AS treinamentos_pendentes_exib,
       relatorio.protege(epi_nunca_entregue) AS epi_nunca_entregue, relatorio.exibe(epi_nunca_entregue) AS epi_nunca_entregue_exib,
       relatorio.protege(epi_troca_vencida) AS epi_troca_vencida, relatorio.exibe(epi_troca_vencida) AS epi_troca_vencida_exib
FROM bruto;
COMMENT ON VIEW relatorio.vw_sst_pendencias IS 'Pessoas com pendências de SST: exame vencido ou vencendo, treinamento, EPI.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_fila_validacao_rh AS
WITH base AS (
  SELECT k.id_caso, c.id_setor, k.atualizado_em,
         COALESCE(NULLIF(d.elem ->> 'tipo', ''), 'SEM_TIPO') AS tipo_divergencia
  FROM orquestracao.caso k
  JOIN cadastro.colaborador c USING (id_colaborador)
  LEFT JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(k.divergencias) = 'array' AND jsonb_array_length(k.divergencias) > 0
                                              THEN k.divergencias ELSE '[{}]'::jsonb END) d(elem) ON true
  WHERE k.estado = 'EM_VALIDACAO_RH'
), bruto AS (
  SELECT CASE WHEN GROUPING(s.id_setor) = 0 THEN 'SETOR' WHEN GROUPING(a.id_area) = 0 THEN 'AREA' ELSE 'EMPRESA' END AS nivel,
         b.tipo_divergencia, a.id_area, a.nome AS area, s.id_setor, s.nome AS setor,
         count(DISTINCT b.id_caso) AS casos,
         round(extract(epoch FROM (now() - min(b.atualizado_em))) / 3600)::integer AS horas_mais_antigo
  FROM base b JOIN cadastro.setor s ON s.id_setor = b.id_setor JOIN cadastro.area a ON a.id_area = s.id_area
  GROUP BY GROUPING SETS ((b.tipo_divergencia), (b.tipo_divergencia, a.id_area, a.nome),
                          (b.tipo_divergencia, a.id_area, a.nome, s.id_setor, s.nome))
)
SELECT nivel, tipo_divergencia, id_area, area, id_setor, setor,
       relatorio.protege(casos) AS casos, relatorio.exibe(casos) AS casos_exib, horas_mais_antigo
FROM bruto;
COMMENT ON VIEW relatorio.vw_fila_validacao_rh IS 'Casos esperando validação do RH, por tipo de divergência.';

-- ---------------------------------------------------------------------------
CREATE VIEW relatorio.vw_entregas_status AS
WITH bruto AS (
  SELECT date_trunc('month', criada_em)::date AS competencia, canal, tipo, status, count(*) AS total
  FROM orquestracao.entrega GROUP BY 1, 2, 3, 4
)
SELECT competencia, canal, tipo, status, relatorio.protege(total) AS total, relatorio.exibe(total) AS total_exib
FROM bruto;
COMMENT ON VIEW relatorio.vw_entregas_status IS 'Mensagens entregues pelo A0, por mês, canal, tipo e status.';
