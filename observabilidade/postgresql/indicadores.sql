-- Executar pelo mantenedor do banco após aprovação. Nenhum acesso a tabelas é concedido.
BEGIN;
CREATE SCHEMA IF NOT EXISTS grafana_indicadores;
REVOKE ALL ON SCHEMA grafana_indicadores FROM PUBLIC;

CREATE OR REPLACE VIEW grafana_indicadores.colaboradores AS
SELECT count(*) AS total,
       CASE WHEN count(*) FILTER (WHERE situacao = 'ATIVO') >= 5
              AND count(*) FILTER (WHERE situacao = 'DESLIGADO') >= 5
            THEN count(*) FILTER (WHERE situacao = 'ATIVO') END AS ativos,
       CASE WHEN count(*) FILTER (WHERE situacao = 'ATIVO') >= 5
              AND count(*) FILTER (WHERE situacao = 'DESLIGADO') >= 5
            THEN count(*) FILTER (WHERE situacao = 'DESLIGADO') END AS desligados
FROM cadastro.colaborador;

CREATE OR REPLACE VIEW grafana_indicadores.distribuicao_colaboradores AS
SELECT dimensao, categoria, count(*) AS total
FROM cadastro.colaborador c JOIN cadastro.setor s USING (id_setor)
JOIN cadastro.area a USING (id_area) JOIN cadastro.cargo g USING (id_cargo)
CROSS JOIN LATERAL (VALUES ('Área', a.nome), ('Setor', s.nome), ('Cargo', g.nome)) d(dimensao, categoria)
GROUP BY dimensao, categoria HAVING count(*) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.quadro_mensal AS
WITH meses AS (
    SELECT generate_series(date_trunc('month', min(data_admissao)::timestamp),
                           date_trunc('month', CURRENT_DATE::timestamp), interval '1 month') AS mes
    FROM cadastro.colaborador
)
SELECT mes AT TIME ZONE 'America/Sao_Paulo' AS periodo,
       CASE WHEN novos >= 5 THEN novos END AS admissoes,
       CASE WHEN ativos >= 5 THEN ativos END AS quadro
FROM meses
CROSS JOIN LATERAL (
    SELECT count(*) FILTER (WHERE data_admissao >= mes AND data_admissao < mes + interval '1 month') AS novos,
           count(*) FILTER (WHERE data_admissao < mes + interval '1 month'
                            AND (data_desligamento IS NULL OR data_desligamento >= mes + interval '1 month')) AS ativos
    FROM cadastro.colaborador
) c;

-- Dados intermediários identificáveis. A conta do Grafana recebe acesso apenas às views finais.
CREATE OR REPLACE VIEW grafana_indicadores._atividade AS
SELECT m.criada_em AT TIME ZONE 'America/Sao_Paulo' AS momento, c.id_usuario, c.tipo
FROM orquestracao.mensagem m JOIN orquestracao.conversa c USING (id_conversa)
WHERE m.autor = 'PESSOA';

CREATE OR REPLACE VIEW grafana_indicadores.utilizacao AS
SELECT count(DISTINCT a.id_usuario) AS usuarios,
       round(count(*)::numeric / NULLIF(count(DISTINCT a.id_usuario), 0), 2) AS mensagens_por_usuario,
       CASE WHEN count(DISTINCT u.id_colaborador) >= 5
                  AND c.total - count(DISTINCT u.id_colaborador) >= 5
            THEN round(100.0 * count(DISTINCT u.id_colaborador) / NULLIF(c.total, 0), 2) END AS adesao_pct
FROM grafana_indicadores._atividade a JOIN cadastro.usuario u USING (id_usuario)
CROSS JOIN grafana_indicadores.colaboradores c
GROUP BY c.total
HAVING count(DISTINCT a.id_usuario) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.atividade_periodica AS
WITH atividade AS (
    SELECT *, min(momento) OVER (PARTITION BY id_usuario) AS primeira
    FROM grafana_indicadores._atividade
)
SELECT date_trunc(granularidade, momento) AT TIME ZONE 'America/Sao_Paulo' AS periodo,
       granularidade, count(*) AS mensagens, count(DISTINCT id_usuario) AS usuarios,
       CASE WHEN count(DISTINCT id_usuario) FILTER (WHERE date_trunc(granularidade, primeira) = date_trunc(granularidade, momento)) >= 5
            THEN count(DISTINCT id_usuario) FILTER (WHERE date_trunc(granularidade, primeira) = date_trunc(granularidade, momento)) END AS novos
FROM atividade CROSS JOIN (VALUES ('day'), ('week'), ('month'), ('year')) g(granularidade)
GROUP BY 1, 2 HAVING count(DISTINCT id_usuario) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.padroes_uso AS
SELECT dimensao, faixa, count(*) AS mensagens
FROM grafana_indicadores._atividade
CROSS JOIN LATERAL (VALUES ('Hora local', extract(hour FROM momento)::text),
                          ('Dia ISO (1=seg)', extract(isodow FROM momento)::text),
                          ('Tipo de conversa', tipo)) d(dimensao, faixa)
GROUP BY dimensao, faixa HAVING count(DISTINCT id_usuario) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.frequencia_uso AS
WITH por_usuario AS (
    SELECT count(*) AS mensagens FROM grafana_indicadores._atividade GROUP BY id_usuario
)
SELECT CASE WHEN mensagens = 1 THEN '1' WHEN mensagens <= 5 THEN '2–5'
            WHEN mensagens <= 20 THEN '6–20' ELSE '21+' END AS faixa,
       count(*) AS usuarios
FROM por_usuario GROUP BY 1 HAVING count(*) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.tarefas AS
SELECT date_trunc('month', enviada_em AT TIME ZONE 'America/Sao_Paulo') AT TIME ZONE 'America/Sao_Paulo' AS periodo,
       t.destino, t.acao, t.status, count(*) AS total
FROM orquestracao.tarefa_agente t JOIN orquestracao.caso c USING (id_caso)
WHERE t.acao IN (
    'a1.conversar', 'a1.processar_documento', 'a1.confirmar', 'a1.registrar_formulario',
    'a1.aplicar_decisao_rh', 'a1.registrar_baixa_fisica', 'a2.responder', 'a2.orientar_epi',
    'a2.acompanhar_afastamento', 'a2.gerar_lembretes', 'a2.recomendar_beneficios',
    'a3.abrir_acompanhamento', 'a3.avisar_evento', 'a3.verificar_caso', 'a3.rotina_diaria',
    'a3.consultar_dados', 'a3.consultar_alertas'
)
GROUP BY 1, 2, 3, 4 HAVING count(DISTINCT c.id_colaborador) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.fluxos AS
WITH eventos AS (
    SELECT criado_em AT TIME ZONE 'America/Sao_Paulo' AS momento, 'Atestados' AS indicador,
           tipo AS categoria, situacao_validacao AS estado, id_colaborador AS pessoa
    FROM afastamento.atestado
    UNION ALL
    SELECT aberto_em AT TIME ZONE 'America/Sao_Paulo', 'Casos A0', origem, estado, id_colaborador FROM orquestracao.caso
    UNION ALL
    SELECT inicio::timestamp, 'Férias registradas', 'Férias', situacao, id_colaborador FROM cadastro.ferias
    UNION ALL
    SELECT aderido_em::timestamp, 'Adesões a benefícios', 'Benefícios', 'Adesão', id_colaborador FROM cadastro.colaborador_beneficio
    UNION ALL
    SELECT criado_em AT TIME ZONE 'America/Sao_Paulo', 'Lembretes gerados', 'Pausas', 'Gerado', id_colaborador FROM bem_estar.lembrete
    UNION ALL
    SELECT competencia::timestamp, 'Recomendações', 'Benefícios', coalesce(resposta, 'Sem resposta'), id_colaborador FROM bem_estar.recomendacao_beneficio
    UNION ALL
    SELECT enviado_em AT TIME ZONE 'America/Sao_Paulo', 'Anexos recebidos', 'Anexos', 'Recebido', u.id_colaborador
    FROM orquestracao.arquivo JOIN cadastro.usuario u ON u.id_usuario = enviado_por
)
SELECT date_trunc('month', momento) AT TIME ZONE 'America/Sao_Paulo' AS periodo,
       indicador, categoria, estado, count(*) AS total
FROM eventos GROUP BY 1, 2, 3, 4 HAVING count(DISTINCT pessoa) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.contas_usuario AS
WITH contagem AS (
    SELECT count(*) AS total, count(*) FILTER (WHERE ativo) AS habilitadas,
           count(*) FILTER (WHERE NOT ativo) AS desabilitadas
    FROM cadastro.usuario
)
SELECT total,
       CASE WHEN habilitadas >= 5 AND desabilitadas >= 5 THEN habilitadas END AS habilitadas,
       CASE WHEN habilitadas >= 5 AND desabilitadas >= 5 THEN desabilitadas END AS desabilitadas
FROM contagem;

CREATE OR REPLACE VIEW grafana_indicadores.contas_por_perfil AS
WITH perfis(perfil) AS (
    VALUES ('ADMIN'), ('RH'), ('COLABORADOR'), ('GESTOR'), ('TST'), ('AUDITOR')
), contagens AS (
    SELECT p.perfil, count(u.id_usuario) AS total
    FROM perfis p LEFT JOIN cadastro.usuario u USING (perfil)
    GROUP BY p.perfil
), protecao AS (
    SELECT *, count(*) FILTER (WHERE total BETWEEN 1 AND 4) OVER () AS grupos_pequenos,
           min(total) FILTER (WHERE total >= 5) OVER () AS menor_grupo_publicavel
    FROM contagens
)
SELECT perfil,
       CASE WHEN total BETWEEN 1 AND 4
              OR (grupos_pequenos = 1 AND total = menor_grupo_publicavel)
            THEN NULL ELSE total END AS contas
FROM protecao;

CREATE OR REPLACE VIEW grafana_indicadores.cadastros_usuario_mensais AS
SELECT date_trunc('month', criado_em AT TIME ZONE 'America/Sao_Paulo')
           AT TIME ZONE 'America/Sao_Paulo' AS periodo,
       count(*) AS contas_criadas
FROM cadastro.usuario
GROUP BY 1 HAVING count(*) >= 5;

CREATE OR REPLACE VIEW grafana_indicadores.logins_mensais AS
SELECT date_trunc('month', ocorrido_em AT TIME ZONE 'America/Sao_Paulo')
           AT TIME ZONE 'America/Sao_Paulo' AS periodo,
       count(*) AS logins, count(DISTINCT id_usuario) AS usuarios
FROM orquestracao.log_acesso
WHERE evento = 'LOGIN_OK' AND id_usuario IS NOT NULL
GROUP BY 1 HAVING count(DISTINCT id_usuario) >= 5;

COMMIT;
