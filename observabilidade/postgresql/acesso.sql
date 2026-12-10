-- Pré-requisito: login grafana_sinergia dedicado e sem associação a outros papéis,
-- criado pelo administrador com segredo fornecido fora do arquivo.
BEGIN;
ALTER ROLE grafana_sinergia SET default_transaction_read_only = on;
ALTER ROLE grafana_sinergia SET statement_timeout = '5s';
DO $$ BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO grafana_sinergia', current_database());
END $$;
GRANT USAGE ON SCHEMA grafana_indicadores TO grafana_sinergia;
GRANT SELECT ON grafana_indicadores.colaboradores, grafana_indicadores.distribuicao_colaboradores,
    grafana_indicadores.quadro_mensal, grafana_indicadores.utilizacao,
    grafana_indicadores.atividade_periodica, grafana_indicadores.padroes_uso,
    grafana_indicadores.frequencia_uso, grafana_indicadores.tarefas, grafana_indicadores.fluxos,
    grafana_indicadores.contas_usuario, grafana_indicadores.contas_por_perfil,
    grafana_indicadores.cadastros_usuario_mensais, grafana_indicadores.logins_mensais
    TO grafana_sinergia;
COMMIT;
