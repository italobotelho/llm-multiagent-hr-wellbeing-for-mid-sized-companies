"""sinergia_comum — utilidades compartilhadas por todos os serviços do SinergIA 2.

Módulos:
- config: leitura das variáveis de ambiente (.env)
- tempo: "agora" e "hoje" do sistema, respeitando SINERGIA_DATA_REFERENCIA
- bd: conexão ao PostgreSQL com o papel de cada serviço
- cifra: Fernet para segredos guardados no banco (chaves de API, tokens)
- protecao: remoção de CPF e senha de textos livres
- logs: configuração padrão de logs
"""
