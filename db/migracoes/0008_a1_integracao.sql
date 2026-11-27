-- Vínculo opcional para preservar os registros históricos e a carga fictícia.
ALTER TABLE afastamento.atestado ADD COLUMN id_caso_a0 integer UNIQUE;

-- A resposta e a alteração do atestado são confirmadas na mesma transação.
CREATE TABLE afastamento.resultado_a1 (
    id_mensagem uuid PRIMARY KEY,
    assinatura text NOT NULL,
    resultado jsonb NOT NULL
);
