-- 0001 — Schemas e funções utilitárias.
-- Aplicada pelo db-init (superusuário). Ver docs/BANCO.md.

CREATE SCHEMA IF NOT EXISTS cadastro;
CREATE SCHEMA IF NOT EXISTS afastamento;
CREATE SCHEMA IF NOT EXISTS bem_estar;
CREATE SCHEMA IF NOT EXISTS apoio;
CREATE SCHEMA IF NOT EXISTS orquestracao;
CREATE SCHEMA IF NOT EXISTS configuracao;
CREATE SCHEMA IF NOT EXISTS relatorio;
CREATE SCHEMA IF NOT EXISTS langgraph;

COMMENT ON SCHEMA cadastro IS 'Empresa, pessoas, usuários, ponto, férias, SST, benefícios, parâmetros. Gravado pela carga; o A0 grava só colunas indicadas.';
COMMENT ON SCHEMA afastamento IS 'Atestados e afastamentos. Dono: A1 (agente real, futuro).';
COMMENT ON SCHEMA bem_estar IS 'Pausas, lembretes e recomendações de benefícios. Dono: A2 (futuro).';
COMMENT ON SCHEMA apoio IS 'Alertas, avisos, EPIs e indicadores. Dono: A3 (futuro); o A2 só abre solicitação de EPI.';
COMMENT ON SCHEMA orquestracao IS 'Casos, conversas, tráfego com os agentes, entregas, sessões, auditoria. Dono: A0.';
COMMENT ON SCHEMA configuracao IS 'Assuntos, agentes, integrações, modelos de mensagem, jobs, histórico. Dono: A0.';
COMMENT ON SCHEMA relatorio IS 'Só visões (com grupo mínimo) para dashboards e chat de dados do RH. Ninguém grava.';
COMMENT ON SCHEMA langgraph IS 'Checkpoints do LangGraph (conversas do A0).';

-- Trigger genérico para tabelas "só inserção" (auditoria): recusa UPDATE e DELETE.
CREATE OR REPLACE FUNCTION public.somente_insercao() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'A tabela %.% aceita só inserção (% recusado)', TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP
    USING ERRCODE = 'insufficient_privilege';
END $$;
COMMENT ON FUNCTION public.somente_insercao() IS 'Usado nas tabelas de auditoria: impede UPDATE e DELETE.';

-- Atualiza a coluna atualizado_em automaticamente.
CREATE OR REPLACE FUNCTION public.tocar_atualizado_em() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.atualizado_em := now();
  RETURN NEW;
END $$;

-- "Hoje" do sistema: respeita SINERGIA_DATA_REFERENCIA (o db-init grava em sinergia.hoje no banco).
CREATE OR REPLACE FUNCTION public.hoje_sistema() RETURNS date
LANGUAGE sql STABLE AS $$
  SELECT COALESCE(NULLIF(current_setting('sinergia.hoje', true), '')::date,
                  (now() AT TIME ZONE 'America/Sao_Paulo')::date)
$$;
COMMENT ON FUNCTION public.hoje_sistema() IS 'Data de referência do sistema (decisão D12) ou a data atual em America/Sao_Paulo.';
