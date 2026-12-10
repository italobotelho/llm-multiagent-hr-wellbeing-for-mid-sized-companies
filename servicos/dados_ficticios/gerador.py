"""Gerador do banco fictício (seção 7).

Monta tudo em memória (dicionário tabela → lista de linhas, com ids explícitos) e devolve para
`semear.py` gravar com COPY. Semente fixa (SEED) e datas relativas ao "hoje" do sistema
(SINERGIA_DATA_REFERENCIA ou a data real), então a mesma data gera o mesmo banco.

Ids fixos usados pelos padrões plantados (seção 7.3) e pelo histórico do A0 estão em PADROES
e CASOS_A0 e documentados em docs/BANCO.md.
"""

from __future__ import annotations

import random
from collections import defaultdict
from datetime import date, datetime, time, timedelta

import numpy as np
from faker import Faker
from sinergia_comum.tempo import FUSO

from . import catalogo as cat
from .util import Calendario, br, cpf_ficticio, sem_acento, slug, somar_anos, somar_meses

N_COLABORADORES = 400
N_DESLIGADOS = 20

# Colaboradores reservados (ids) — não recebem eventos aleatórios nos últimos 60 dias.
PADROES = {
    "funcionario_roteiro": 2,  # matrícula 10002, Montagem e Pintura, sem casos
    "A3.1_ponto_no_afastamento": [21, 22, 23],
    "A3.2_atestados_mesmo_setor": [31, 32, 33, 34],  # Soldagem, últimos 7 dias
    "A3.3_concessivo_vencendo": [41, 42, 43, 44, 45, 46],
    "A3.3_setor_ferias": "Expedição",
    "A3.4_epi_nunca_entregue": [51, 52, 53, 54, 55],
    "A3.4_epi_troca_vencida": [56, 57, 58, 59, 60],
    "A3.4_ca_vencendo": [3, 7, 12],  # ids de EPI
    "A3.4_solicitacao_parada": [61, 62, 63],
    "A3.5_original_sem_baixa": [71, 72, 73, 74, 75],
    "A3.6_passa_16_dias": 81,
    "A3.6_retorno_sem_exame": 82,
}
RESERVADOS_ATE = 140  # ids 1..140 ficam livres de eventos aleatórios recentes

# Histórico do A0: (id_colaborador, estado final, origem, detalhe)
CASOS_A0 = [
    (101, "EM_VALIDACAO_RH", "FORMULARIO", "PROFISSIONAL_FORA_DA_LISTA"),
    (102, "EM_VALIDACAO_RH", "FORMULARIO", "CLINICA_DESCONHECIDA"),
    (103, "EM_VALIDACAO_RH", "CHAT", "NOME_DIFERENTE"),
    (104, "EM_VALIDACAO_RH", "CHAT", "VALOR_CONFIRMADO_DIFERE"),
    (105, "EM_VALIDACAO_RH", "CHAT", "BAIXA_CONFIANCA_CORRIGIDA"),
    (21, "ESCALADO", "FORMULARIO", "divergencia_ponto"),
    (22, "ESCALADO", "CHAT", "divergencia_ponto"),
    (106, "ESCALADO", "CHAT", "sem_conferencia"),
    (107, "NOVO", "CHAT", "pediu_foto"),
    (108, "NOVO", "FORMULARIO", "correcao_pedida"),
    (109, "RECEBIDO", "CHAT", "recente"),
    (110, "RECEBIDO", "CHAT", "sem_conferencia_24h"),
    (111, "VALIDADO", "FORMULARIO", ""),
    (112, "VALIDADO", "CHAT", ""),
    *[(i, "EM_ACOMPANHAMENTO", "FORMULARIO" if i % 2 else "CHAT", "") for i in range(113, 121)],
    *[(i, "ENCERRADO", "FORMULARIO" if i % 2 else "CHAT", "retorno") for i in range(121, 127)],
    (127, "ENCERRADO", "FORMULARIO", "rejeitado"),
    (128, "ENCERRADO", "CHAT", "rejeitado"),
]

TIPOS_ATESTADO = [
    "ATESTADO_MEDICO",
    "ATESTADO_ODONTOLOGICO",
    "DECLARACAO_COMPARECIMENTO",
    "ACOMPANHAMENTO_FAMILIAR",
]
PESO_TIPO = [0.62, 0.12, 0.16, 0.10]
SAZONAL = {
    1: 0.85,
    2: 0.85,
    3: 1.0,
    4: 1.0,
    5: 1.45,
    6: 1.55,
    7: 1.45,
    8: 1.0,
    9: 1.0,
    10: 1.0,
    11: 1.0,
    12: 0.85,
}

NOMES_TIPO = {
    "ATESTADO_MEDICO": "Atestado médico",
    "ATESTADO_ODONTOLOGICO": "Atestado odontológico",
    "DECLARACAO_COMPARECIMENTO": "Declaração de comparecimento",
    "ACOMPANHAMENTO_FAMILIAR": "Acompanhamento familiar",
}


def dt(d: date, h: int = 9, m: int = 0) -> datetime:
    return datetime.combine(d, time(h, m), tzinfo=FUSO)


class Gerador:
    def __init__(self, seed: int, hoje: date, agora: datetime):
        self.rng = random.Random(seed)
        self.np = np.random.default_rng(seed)
        self.fake = Faker("pt_BR")
        self.fake.seed_instance(seed)
        self.R = hoje
        self.agora = agora
        self.cal = Calendario(range(hoje.year - 20, hoje.year + 2))
        self.t: dict[str, list[dict]] = defaultdict(list)
        self.ids: dict[str, int] = defaultdict(int)
        # ocupação por colaborador: lista de (inicio, fim, motivo) para não sobrepor férias e atestados
        self.ocupado: dict[int, list[tuple[date, date, str]]] = defaultdict(list)
        self.resumo: dict[str, object] = {}

    # ------------------------------------------------------------------ util
    def novo_id(self, tabela: str) -> int:
        self.ids[tabela] += 1
        return self.ids[tabela]

    def add(self, tabela: str, **linha) -> dict:
        self.t[tabela].append(linha)
        return linha

    def livre(self, idc: int, ini: date, fim: date) -> bool:
        return all(fim < a or ini > b for a, b, _ in self.ocupado[idc])

    def ativo_em(self, c: dict, d: date) -> bool:
        return c["data_admissao"] <= d and (c["data_desligamento"] is None or c["data_desligamento"] >= d)

    # ------------------------------------------------------------------ estrutura
    def estrutura(self) -> None:
        for i, (nome, uf, ibge) in enumerate(cat.MUNICIPIOS, 1):
            self.add("cadastro.municipio", id_municipio=i, nome=nome, uf=uf, codigo_ibge=ibge)
        self.add("cadastro.empresa", id_empresa=1, id_municipio=1, **cat.EMPRESA)
        self.setor_id: dict[str, int] = {}
        self.setor_area: dict[int, int] = {}
        id_setor = 0
        for id_area, (area, setores) in enumerate(cat.AREAS.items(), 1):
            self.add("cadastro.area", id_area=id_area, id_empresa=1, nome=area)
            for s in setores:
                id_setor += 1
                self.setor_id[s] = id_setor
                self.setor_area[id_setor] = id_area
                self.add("cadastro.setor", id_setor=id_setor, id_area=id_area, nome=s, id_gestor=None)
        self.cargo_id = {}
        for i, (nome, (risco, cbo)) in enumerate(cat.CARGOS.items(), 1):
            self.cargo_id[nome] = i
            self.add("cadastro.cargo", id_cargo=i, nome=nome, cbo=cbo, grau_risco=risco)
        self.cargo_risco = {self.cargo_id[n]: r for n, (r, _) in cat.CARGOS.items()}

        self.epi_id = {}
        self.epi_vida = {}
        ca_vencendo = dict(zip(PADROES["A3.4_ca_vencendo"], [5, 12, 25], strict=True))
        for i, (nome, vida, nr) in enumerate(cat.EPIS, 1):
            self.epi_id[nome] = i
            self.epi_vida[i] = vida
            validade = self.R + timedelta(days=ca_vencendo.get(i, self.rng.randint(200, 1100)))
            self.add(
                "cadastro.epi",
                id_epi=i,
                nome=nome,
                ca=str(10000 + i * 731 % 90000),
                validade_ca=validade,
                vida_util_dias=vida,
                nr=nr,
            )
        self.epis_cargo = defaultdict(list)
        for cargo, epis in cat.EPI_CARGO.items():
            for e in dict.fromkeys(epis):
                self.epis_cargo[self.cargo_id[cargo]].append(self.epi_id[e])
                self.add(
                    "cadastro.cargo_epi", id_cargo=self.cargo_id[cargo], id_epi=self.epi_id[e], quantidade=1
                )
        for cargo in cat.CARGOS:  # cargos sem lista própria usam o básico
            if cargo not in cat.EPI_CARGO:
                for e in cat.EPI_BASICO[:1]:
                    self.epis_cargo[self.cargo_id[cargo]].append(self.epi_id[e])
                    self.add(
                        "cadastro.cargo_epi",
                        id_cargo=self.cargo_id[cargo],
                        id_epi=self.epi_id[e],
                        quantidade=1,
                    )

        self.trein_id = {}
        self.trein_validade = {}
        for i, (nome, (nr, ch, val)) in enumerate(cat.TREINAMENTOS.items(), 1):
            self.trein_id[nome] = i
            self.trein_validade[i] = val
            self.add(
                "cadastro.treinamento",
                id_treinamento=i,
                nome=nome,
                nr=nr,
                carga_horaria_h=ch,
                validade_meses=val,
            )
        self.trein_cargo = defaultdict(list)
        for cargo in cat.CARGOS:
            lista = cat.TREIN_CARGO.get(cargo, cat.TREIN_PRODUCAO)
            for t in lista:
                self.trein_cargo[self.cargo_id[cargo]].append(self.trein_id[t])
                self.add(
                    "cadastro.cargo_treinamento",
                    id_cargo=self.cargo_id[cargo],
                    id_treinamento=self.trein_id[t],
                )

        self.benef_id = {}
        for i, (nome, (catg, desc, custo, eleg, _)) in enumerate(cat.BENEFICIOS.items(), 1):
            self.benef_id[nome] = i
            self.add(
                "cadastro.beneficio",
                id_beneficio=i,
                nome=nome,
                categoria=catg,
                descricao=desc,
                custo_mensal=custo,
                elegibilidade=eleg,
            )
        for d, nome, tipo in self.cal.lista:
            if self.R.year - 3 <= d.year <= self.R.year + 1:
                self.add("cadastro.feriado", data=d, nome=nome, tipo=tipo)

    # ------------------------------------------------------------------ pessoas
    def pessoas(self) -> None:
        rng = self.rng
        tamanhos = dict(cat.TAMANHO_SETOR)
        total = sum(tamanhos.values())
        # ajusta para exatamente N_COLABORADORES (proporcional)
        escala = {s: n * N_COLABORADORES / total for s, n in tamanhos.items()}
        tamanhos = {s: int(v) for s, v in escala.items()}
        for s in sorted(escala, key=lambda s: escala[s] - int(escala[s]), reverse=True)[
            : N_COLABORADORES - sum(tamanhos.values())
        ]:
            tamanhos[s] += 1
        vagas = [s for s, n in tamanhos.items() for _ in range(n)]
        rng.shuffle(vagas)
        # Atribuições forçadas (padrões e roteiro): troca de vaga com alguém do setor certo.
        forcar = {
            PADROES["funcionario_roteiro"]: "Montagem e Pintura",
            113: "Montagem e Pintura",
            121: "Montagem e Pintura",
        }
        forcar.update({i: "Soldagem" for i in PADROES["A3.2_atestados_mesmo_setor"]})
        for idc, setor in forcar.items():
            pos = idc - 1
            if vagas[pos] != setor:
                j = next(k for k in range(len(vagas)) if vagas[k] == setor and (k + 1) not in forcar)
                vagas[pos], vagas[j] = vagas[j], vagas[pos]

        reservados = set(range(1, RESERVADOS_ATE + 1))
        desligados = set(rng.sample([i for i in range(141, N_COLABORADORES + 1)], N_DESLIGADOS))
        cpfs: set[str] = set()
        emails: set[str] = set()
        self.colab: dict[int, dict] = {}
        for idc in range(1, N_COLABORADORES + 1):
            setor = vagas[idc - 1]
            id_setor = self.setor_id[setor]
            cargos, pesos = zip(*cat.CARGOS_SETOR[setor], strict=True)
            cargo = rng.choices(cargos, pesos)[0]
            sexo = "M" if rng.random() < 0.72 else "F"
            primeiro = self.fake.first_name_male() if sexo == "M" else self.fake.first_name_female()
            sobrenomes = [self.fake.last_name(), self.fake.last_name()]
            nome = f"{primeiro} {' '.join(sobrenomes)}"
            idade = rng.randint(19, 63)
            nasc = self.R - timedelta(days=idade * 365 + rng.randint(0, 364))
            min_adm = max(somar_anos(nasc, 18), self.R - timedelta(days=365 * 20))
            if idc in reservados:
                max_adm = self.R - timedelta(days=365 * 2 + 30)
            elif idc > 385:
                max_adm = self.R - timedelta(days=40)
            else:
                max_adm = self.R - timedelta(days=200)
            if min_adm > max_adm:  # jovem demais para a admissão exigida: fica um pouco mais velho
                nasc = somar_anos(max_adm, -18) - timedelta(days=rng.randint(30, 900))
                min_adm = max(somar_anos(nasc, 18), max_adm - timedelta(days=365))
            adm = min_adm + timedelta(days=rng.randint(0, (max_adm - min_adm).days))
            if idc in PADROES["A3.3_concessivo_vencendo"]:
                # limite concessivo do 2º período = admissão + 3 anos - 1 dia → cai entre hoje+10 e hoje+50
                adm = somar_anos(self.R + timedelta(days=rng.randint(10, 50)), -3) + timedelta(days=1)
                if adm < somar_anos(nasc, 18):
                    nasc = somar_anos(adm, -18) - timedelta(days=rng.randint(30, 3000))
            deslig = None
            if idc in desligados:
                # desligado entre 200 dias depois da admissão e 10 dias atrás (no máximo 540 dias atrás)
                cedo = max(adm + timedelta(days=200), self.R - timedelta(days=540))
                tarde = self.R - timedelta(days=10)
                deslig = (
                    tarde if cedo >= tarde else cedo + timedelta(days=rng.randint(0, (tarde - cedo).days))
                )
            if setor in cat.SETORES_ADMINISTRATIVOS or idc == PADROES["funcionario_roteiro"]:
                jornada = ("08:00", "17:00")
            else:
                jornada = rng.choices(cat.JORNADAS, [0.25, 0.25, 0.3, 0.2])[0]
            cpf = cpf_ficticio(rng)
            while cpf in cpfs:
                cpf = cpf_ficticio(rng)
            cpfs.add(cpf)
            base_email = f"{slug(primeiro)}.{slug(sobrenomes[-1])}"
            email, n = base_email, 1
            while email in emails:
                n += 1
                email = f"{base_email}{n}"
            emails.add(email)
            if idc == PADROES["funcionario_roteiro"]:
                cargo = "Montador"
            c = self.add(
                "cadastro.colaborador",
                id_colaborador=idc,
                matricula=10000 + idc,
                nome=nome,
                cpf=cpf,
                data_nascimento=nasc,
                sexo=sexo,
                id_setor=id_setor,
                id_cargo=self.cargo_id[cargo],
                data_admissao=adm,
                situacao="DESLIGADO" if deslig else "ATIVO",
                data_desligamento=deslig,
                jornada_inicio=time.fromisoformat(jornada[0]),
                jornada_fim=time.fromisoformat(jornada[1]),
                dependentes=rng.choices([0, 1, 2, 3], [0.35, 0.3, 0.25, 0.1])[0],
                id_municipio=rng.choices(range(1, len(cat.MUNICIPIOS) + 1), cat.PESO_MUNICIPIO)[0],
                email=f"{email}@funcionarios.horizonte.example",
                email_confirmado_em=dt(adm, 10),
                telefone=f"(19) 9{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}",
                preferencia_aviso="PAINEL_EMAIL" if (idc == 2 or rng.random() < 0.55) else "PAINEL",
            )
            self.colab[idc] = c
        self.ativos = [c for c in self.colab.values() if c["situacao"] == "ATIVO"]

        # Gestor de cada setor: o supervisor (se houver) ou o mais antigo, fora dos reservados.
        self.gestor_setor = {}
        for s in self.t["cadastro.setor"]:
            membros = [
                c
                for c in self.ativos
                if c["id_setor"] == s["id_setor"] and c["id_colaborador"] > RESERVADOS_ATE
            ]
            sup = [c for c in membros if c["id_cargo"] == self.cargo_id["Supervisor de Produção"]]
            g = (sup or sorted(membros, key=lambda c: c["data_admissao"]))[0]
            s["id_gestor"] = g["id_colaborador"]
            self.gestor_setor[s["id_setor"]] = g["id_colaborador"]

    # ------------------------------------------------------------------ usuários
    def usuarios(self, senha_hash: str) -> None:
        for c in self.colab.values():
            idc = c["id_colaborador"]
            aceitou = (
                None
                if idc == PADROES["funcionario_roteiro"] or self.rng.random() < 0.3
                else dt(c["data_admissao"] + timedelta(days=1), 8)
            )
            self.add(
                "cadastro.usuario",
                id_usuario=idc,
                login=str(c["matricula"]),
                nome_exibicao=c["nome"].split()[0] + " " + c["nome"].split()[-1],
                perfil="COLABORADOR",
                id_colaborador=idc,
                senha_hash=senha_hash,
                ativo=c["situacao"] == "ATIVO",
                trocar_senha=False,
                aceitou_privacidade_em=aceitou,
            )
        prox = N_COLABORADORES
        self.usuario_especial = {}
        especiais = [
            ("admin", "Administração do SinergIA", "ADMIN"),
            ("rh", "Equipe de RH", "RH"),
            ("gestor", "Gestor de Montagem e Pintura", "GESTOR"),
            ("tst", "Técnico de Segurança", "TST"),
            ("auditor", "Auditoria Interna", "AUDITOR"),
        ]
        for login, nome, perfil in especiais:
            prox += 1
            self.usuario_especial[login] = prox
            self.add(
                "cadastro.usuario",
                id_usuario=prox,
                login=login,
                nome_exibicao=nome,
                perfil=perfil,
                id_colaborador=None,
                senha_hash=senha_hash,
                ativo=True,
                trocar_senha=False,
                aceitou_privacidade_em=dt(self.R - timedelta(days=90)),
            )
        self.add(
            "cadastro.usuario_setor",
            id_usuario=self.usuario_especial["gestor"],
            id_setor=self.setor_id["Montagem e Pintura"],
        )
        for s in self.t["cadastro.setor"]:
            if s["nome"] == "Montagem e Pintura":
                continue
            prox += 1
            login = f"gestor-{slug(s['nome'])}"
            self.usuario_especial[login] = prox
            self.add(
                "cadastro.usuario",
                id_usuario=prox,
                login=login,
                nome_exibicao=f"Gestor de {s['nome']}",
                perfil="GESTOR",
                id_colaborador=None,
                senha_hash=senha_hash,
                ativo=True,
                trocar_senha=False,
                aceitou_privacidade_em=dt(self.R - timedelta(days=90)),
            )
            self.add("cadastro.usuario_setor", id_usuario=prox, id_setor=s["id_setor"])

    # ------------------------------------------------------------------ férias
    def ferias(self) -> None:
        rng = self.rng
        R = self.R
        a33 = set(PADROES["A3.3_concessivo_vencendo"])
        self.periodo_aberto = {}  # idc -> id_periodo mais recente sem férias
        for c in self.colab.values():
            idc = c["id_colaborador"]
            fim_vinculo = c["data_desligamento"] or R + timedelta(days=400)
            k = 0
            while True:
                ini = somar_anos(c["data_admissao"], k)
                fim = somar_anos(c["data_admissao"], k + 1) - timedelta(days=1)
                limite = somar_anos(c["data_admissao"], k + 2) - timedelta(days=1)
                k += 1
                if ini > min(R, fim_vinculo):
                    break
                if fim < R - timedelta(days=365 * 3):
                    continue
                idp = self.novo_id("periodo")
                per = self.add(
                    "cadastro.periodo_aquisitivo",
                    id_periodo=idp,
                    id_colaborador=idc,
                    inicio=ini,
                    fim=fim,
                    limite_concessivo=limite,
                    dias_direito=30,
                    dias_gozados=0,
                )
                if fim >= R or fim >= fim_vinculo:  # período em curso ou interrompido pelo desligamento
                    continue
                if idc in a33 and limite > R:
                    self.periodo_aberto[idc] = idp  # padrão A3.3: vencendo sem férias
                    continue
                if limite < R:
                    escolha = "concluida"
                elif (limite - R).days < 75:
                    escolha = "obrigatoria"
                else:
                    escolha = rng.choices(["concluida", "programada", "nada"], [0.5, 0.25, 0.25])[0]
                if escolha == "nada":
                    self.periodo_aberto[idc] = idp
                    continue
                if escolha == "concluida":
                    lo, hi = fim + timedelta(days=1), min(limite, R) - timedelta(days=31)
                elif escolha == "programada":
                    lo, hi = R + timedelta(days=5), min(limite - timedelta(days=30), R + timedelta(days=90))
                else:  # obrigatória: já marcada (passada, em gozo ou futura) antes do limite
                    lo, hi = (
                        max(fim + timedelta(days=1), R - timedelta(days=200)),
                        limite - timedelta(days=30),
                    )
                hi = min(hi, fim_vinculo - timedelta(days=31))
                if hi < lo:
                    self.periodo_aberto[idc] = idp
                    continue
                for _ in range(10):
                    inicio = lo + timedelta(days=rng.randint(0, (hi - lo).days))
                    inicio = self.cal.proximo_util(inicio)
                    blocos = [30] if rng.random() < 0.8 else [20, 10]
                    ok = True
                    planos = []
                    cursor = inicio
                    for b in blocos:
                        f = cursor + timedelta(days=b - 1)
                        if not self.livre(idc, cursor, f):
                            ok = False
                            break
                        planos.append((cursor, f, b))
                        cursor = self.cal.proximo_util(f + timedelta(days=rng.randint(30, 90)))
                    if ok:
                        break
                else:
                    continue
                gozados = 0
                for ini_f, fim_f, dias in planos:
                    sit = "CONCLUIDA" if fim_f < R else ("EM_GOZO" if ini_f <= R else "PROGRAMADA")
                    self.add(
                        "cadastro.ferias",
                        id_ferias=self.novo_id("ferias"),
                        id_colaborador=idc,
                        id_periodo=idp,
                        inicio=ini_f,
                        fim=fim_f,
                        dias=dias,
                        situacao=sit,
                    )
                    self.ocupado[idc].append((ini_f, fim_f, "ferias"))
                    if sit == "CONCLUIDA":
                        gozados += dias
                per["dias_gozados"] = gozados

        # Setor com mais de 30% de férias no mês seguinte (A3.3).
        prox_mes = somar_meses(R.replace(day=1), 1)
        fim_prox = somar_meses(prox_mes, 1) - timedelta(days=1)
        setor = self.setor_id[PADROES["A3.3_setor_ferias"]]
        membros = [c for c in self.ativos if c["id_setor"] == setor]
        em_ferias = [c for c in membros if not self.livre(c["id_colaborador"], prox_mes, fim_prox)]
        alvo = int(len(membros) * 0.36) + 1
        for c in membros:
            if len(em_ferias) >= alvo:
                break
            idc = c["id_colaborador"]
            if c in em_ferias or idc <= RESERVADOS_ATE:
                continue
            ini = self.cal.proximo_util(prox_mes)
            fim = ini + timedelta(days=19)
            if not self.livre(idc, ini - timedelta(days=5), fim):
                continue
            self.add(
                "cadastro.ferias",
                id_ferias=self.novo_id("ferias"),
                id_colaborador=idc,
                id_periodo=self.periodo_aberto.pop(idc, None),
                inicio=ini,
                fim=fim,
                dias=20,
                situacao="PROGRAMADA",
            )
            self.ocupado[idc].append((ini, fim, "ferias"))
            em_ferias.append(c)
        self.resumo["A3.3_setor_ferias"] = {
            "setor": PADROES["A3.3_setor_ferias"],
            "membros": len(membros),
            "em_ferias_mes_seguinte": len(em_ferias),
        }

    # ------------------------------------------------------------------ profissionais e atestados
    def profissionais(self) -> None:
        self.prof = []
        ufs = ["SP"] * 8 + ["MG", "RJ", "PR"]
        for i in range(1, 41):
            conselho = "CRO" if i > 30 else "CRM"
            sexo = self.rng.random() < 0.5
            nome = (
                (self.fake.first_name_female() if sexo else self.fake.first_name_male())
                + " "
                + self.fake.last_name()
            )
            titulo = ("Dra. " if sexo else "Dr. ") + nome
            p = self.add(
                "cadastro.profissional_saude",
                id_profissional=i,
                nome=titulo,
                conselho=conselho,
                numero=str(self.rng.randint(20000, 199999)),
                uf=self.rng.choice(ufs),
                ativo=i != 40,
                incluido_por="carga",
                incluido_em=dt(self.R - timedelta(days=400)),
            )
            self.prof.append(p)
        for i, nome in enumerate(cat.CLINICAS, 1):
            self.add(
                "cadastro.clinica",
                id_clinica=i,
                nome=nome,
                cnpj=f"{40000000 + i * 1371:08d}0001{i % 90 + 10:02d}",
                id_municipio=1 if i % 4 else 2,
                ativo=True,
                incluido_por="carga",
                incluido_em=dt(self.R - timedelta(days=400)),
            )

    def _profissional(self, tipo: str, fora: bool) -> tuple[int | None, str, dict]:
        conselho = "CRO" if tipo == "ATESTADO_ODONTOLOGICO" else "CRM"
        if fora:
            nome = (
                ("Dr. " if self.rng.random() < 0.5 else "Dra. ")
                + self.fake.first_name()
                + " "
                + self.fake.last_name()
            )
            info = {
                "nome": nome,
                "conselho": conselho,
                "numero": str(self.rng.randint(200000, 299999)),
                "uf": "SP",
            }
            return None, f"{nome} {conselho}-SP {info['numero']}", info
        p = self.rng.choice([p for p in self.prof if p["conselho"] == conselho and p["ativo"]])
        info = {k: p[k] for k in ("nome", "conselho", "numero", "uf")}
        return p["id_profissional"], f"{p['nome']} {p['conselho']}-{p['uf']} {p['numero']}", info

    def _clinica(self, tipo: str, fora: bool = False) -> str:
        if fora:
            return self.rng.choice(cat.CLINICAS_FORA_DA_LISTA)
        odonto = [c for c in cat.CLINICAS if "Odonto" in c]
        return self.rng.choice(
            odonto if tipo == "ATESTADO_ODONTOLOGICO" else [c for c in cat.CLINICAS if c not in odonto]
        )

    def _dias(self, tipo: str) -> int:
        r = self.rng
        if tipo == "ATESTADO_MEDICO":
            return r.choices([1, 2, 3, 4, 5, 7, 10, 14], [30, 22, 18, 8, 9, 6, 4, 3])[0]
        if tipo == "ATESTADO_ODONTOLOGICO":
            return r.choice([1, 1, 2])
        if tipo == "ACOMPANHAMENTO_FAMILIAR":
            return r.choice([1, 1, 2, 3])
        return 1

    def novo_atestado(
        self,
        idc: int,
        tipo: str,
        inicio: date,
        dias: int,
        *,
        situacao: str = "VALIDADO_AUTOMATICO",
        origem: str = "CARGA",
        fora: bool = False,
        clinica_fora: bool = False,
        emissao: date | None = None,
        baixa: bool | None = None,
    ) -> dict:
        ida = self.novo_id("atestado")
        fim = inicio + timedelta(days=dias - 1)
        emissao = emissao or inicio
        id_prof, texto, info = self._profissional(tipo, fora)
        prazo = self.cal.somar_uteis(emissao, 2)
        a = self.add(
            "afastamento.atestado",
            id_atestado=ida,
            id_colaborador=idc,
            tipo=tipo,
            data_emissao=emissao,
            inicio=inicio,
            fim=fim,
            dias=dias,
            id_profissional=id_prof,
            profissional_texto=texto,
            clinica_texto=self._clinica(tipo, clinica_fora),
            origem_registro=origem,
            situacao_validacao=situacao,
            prazo_entrega_original=prazo,
            criado_em=dt(emissao, 10, self.rng.randint(0, 59)),
            id_caso_a0=None,
        )
        a["_prof"] = info
        self.ocupado[idc].append((inicio, fim, "atestado"))
        if baixa is None:
            baixa = situacao not in ("REJEITADO", "EM_VALIDACAO_RH") and (
                prazo < self.R or self.rng.random() < 0.4
            )
        if baixa:
            recebido = min(max(emissao, prazo - timedelta(days=self.rng.randint(0, 2))), self.R)
            self.add(
                "afastamento.baixa_fisica",
                id_atestado=ida,
                recebido_em=dt(recebido, 14, self.rng.randint(0, 59)),
                recebido_por="rh",
            )
        if fora:
            self.add(
                "afastamento.atestado_divergencia",
                id_divergencia=self.novo_id("div"),
                id_atestado=ida,
                tipo="PROFISSIONAL_FORA_DA_LISTA",
                campo="profissional",
                valor_documento=texto,
                valor_informado=None,
                resolvida_por="rh" if situacao in ("VALIDADO_RH", "REJEITADO") else None,
                resolvida_em=dt(emissao + timedelta(days=1), 11)
                if situacao in ("VALIDADO_RH", "REJEITADO")
                else None,
            )
        return a

    def atestados_naturais(self) -> None:
        R = self.R
        inicio = somar_meses(R.replace(day=1), -17)
        media_saz = sum(SAZONAL.values()) / 12
        # ~3,5% dos dias úteis: ~390 ativos × 3,5% ÷ ~2,1 dias úteis por atestado
        lam = 0.035 * len(self.ativos) / 2.1 / media_saz
        d = inicio
        while d < R:
            if self.cal.util(d):
                n = int(self.np.poisson(lam * SAZONAL[d.month]))
                for _ in range(n):
                    self._um_atestado_natural(d)
            d += timedelta(days=1)

    def _um_atestado_natural(self, d: date) -> None:
        r = self.rng
        recente = d >= self.R - timedelta(days=60)
        for _ in range(8):
            c = r.choice(self.ativos if r.random() < 0.95 else list(self.colab.values()))
            idc = c["id_colaborador"]
            if (recente and idc <= RESERVADOS_ATE) or idc == PADROES["funcionario_roteiro"] and recente:
                continue
            tipo = r.choices(TIPOS_ATESTADO, PESO_TIPO)[0]
            dias = self._dias(tipo)
            fim = d + timedelta(days=dias - 1)
            if (
                not self.ativo_em(c, d)
                or not self.ativo_em(c, fim)
                or not self.livre(idc, d - timedelta(days=1), fim + timedelta(days=1))
            ):
                continue
            fora = r.random() < 0.10
            if fora:
                situacao = r.choices(["VALIDADO_RH", "REJEITADO"], [0.9, 0.1])[0]
            else:
                situacao = r.choices(["VALIDADO_AUTOMATICO", "VALIDADO_RH", "REJEITADO"], [0.96, 0.03, 0.01])[
                    0
                ]
            origem = (
                "CARGA"
                if d < self.R - timedelta(days=120)
                else r.choice(["CHAT", "FORMULARIO", "FORMULARIO"])
            )
            emissao = d if r.random() < 0.9 else d - timedelta(days=1)
            self.novo_atestado(
                idc, tipo, d, dias, situacao=situacao, origem=origem, fora=fora, emissao=emissao
            )
            return

    def atestados_plantados(self) -> None:
        R, cal = self.R, self.cal
        self.plantado: dict[str, list[int]] = defaultdict(list)
        self.ponto_forcado: set[tuple[int, date]] = set()
        # A3.1: ponto marcado durante o afastamento (3 casos).
        for idc, recuo in zip(PADROES["A3.1_ponto_no_afastamento"], [12, 9, 15], strict=True):
            ini = cal.anterior_util(R - timedelta(days=recuo))
            a = self.novo_atestado(
                idc, "ATESTADO_MEDICO", ini, 3, origem="FORMULARIO" if idc != 22 else "CHAT"
            )
            self.plantado["A3.1"].append(a["id_atestado"])
            for k in range(3):
                self.ponto_forcado.add((idc, ini + timedelta(days=k)))
        # A3.2: 4 atestados do mesmo setor (Soldagem) em 7 dias.
        for idc, recuo in zip(PADROES["A3.2_atestados_mesmo_setor"], [6, 4, 3, 1], strict=True):
            ini = R - timedelta(days=recuo)
            a = self.novo_atestado(idc, "ATESTADO_MEDICO", ini, self.rng.choice([1, 2]), origem="FORMULARIO")
            self.plantado["A3.2"].append(a["id_atestado"])
        # A3.5: original vencido sem baixa.
        for idc in PADROES["A3.5_original_sem_baixa"]:
            ini = cal.anterior_util(R - timedelta(days=self.rng.randint(10, 20)))
            a = self.novo_atestado(
                idc, "ATESTADO_MEDICO", ini, self.rng.choice([1, 2, 3]), origem="CHAT", baixa=False
            )
            self.plantado["A3.5"].append(a["id_atestado"])
        # A3.6: afastamento passando do 16º dia; e um de 30 dias sem exame de retorno.
        a = self.novo_atestado(
            PADROES["A3.6_passa_16_dias"], "ATESTADO_MEDICO", R - timedelta(days=17), 25, origem="FORMULARIO"
        )
        self.plantado["A3.6_16_dias"].append(a["id_atestado"])
        a = self.novo_atestado(
            PADROES["A3.6_retorno_sem_exame"],
            "ATESTADO_MEDICO",
            R - timedelta(days=33),
            30,
            origem="FORMULARIO",
        )
        self.plantado["A3.6_retorno"].append(a["id_atestado"])

    # ------------------------------------------------------------------ ponto
    def ponto(self) -> list[tuple]:
        """Marcações dos últimos 6 meses (até ontem). Devolve tuplas para COPY (volume grande)."""
        R, r = self.R, self.rng
        linhas = []
        ini = somar_meses(R, -6)
        dias = [
            ini + timedelta(days=i) for i in range((R - ini).days) if self.cal.util(ini + timedelta(days=i))
        ]
        idp = 0
        for c in self.colab.values():
            idc = c["id_colaborador"]
            j_ini = datetime.combine(R, c["jornada_inicio"])
            j_fim = datetime.combine(R, c["jornada_fim"])
            ocup = self.ocupado[idc]
            for d in dias:
                if not self.ativo_em(c, d):
                    continue
                if (idc, d) not in self.ponto_forcado:
                    if any(a <= d <= b for a, b, _ in ocup):
                        continue
                    if r.random() < 0.012:  # falta sem justificativa
                        continue
                atraso = r.randint(6, 40) if r.random() < 0.07 else int(r.gauss(-6, 3))
                e = j_ini + timedelta(minutes=atraso)
                sa = j_ini + timedelta(hours=4, minutes=r.randint(-10, 10))
                va = sa + timedelta(minutes=60 + r.randint(-3, 8))
                s = j_fim + timedelta(minutes=r.randint(-5, 25) if r.random() < 0.9 else r.randint(30, 120))
                idp += 1
                linhas.append(
                    (
                        idp,
                        idc,
                        d,
                        e.time().replace(second=0),
                        sa.time().replace(second=0),
                        va.time().replace(second=0),
                        s.time().replace(second=0),
                    )
                )
        self.resumo["ponto_linhas"] = len(linhas)
        return linhas

    # ------------------------------------------------------------------ SST
    def sst(self) -> None:
        R, r = self.R, self.rng
        sem_retorno = PADROES["A3.6_retorno_sem_exame"]
        for c in self.colab.values():
            idc = c["id_colaborador"]
            fim_v = c["data_desligamento"] or R
            meses = 12 if self.cargo_risco[c["id_cargo"]] >= 3 else 24
            adm = c["data_admissao"] - timedelta(days=r.randint(2, 10))
            exames = [("ADMISSIONAL", adm)]
            d = somar_meses(adm, meses)
            atrasar = idc > RESERVADOS_ATE and r.random() < 0.04  # ~4% com periódico vencido
            while d <= fim_v:
                real = d - timedelta(days=r.randint(0, 25))
                if real > fim_v:
                    break
                exames.append(("PERIODICO", real))
                d = somar_meses(real, meses)
            if atrasar and len(exames) > 1 and c["situacao"] == "ATIVO":
                exames.pop()
            for tipo, real in exames[-3:] if len(exames) > 3 else exames:
                self.add(
                    "cadastro.exame_colaborador",
                    id_exame=self.novo_id("exame"),
                    id_colaborador=idc,
                    tipo=tipo,
                    data_realizacao=real,
                    data_vencimento=somar_meses(real, meses),
                    resultado="APTO" if r.random() < 0.97 else "APTO_COM_RESTRICAO",
                )
            if c["data_desligamento"]:
                self.add(
                    "cadastro.exame_colaborador",
                    id_exame=self.novo_id("exame"),
                    id_colaborador=idc,
                    tipo="DEMISSIONAL",
                    data_realizacao=c["data_desligamento"] - timedelta(days=3),
                    data_vencimento=None,
                    resultado="APTO",
                )
            # Vacinas
            for ano in (R.year - 1, R.year):
                camp = date(ano, 4, 20) + timedelta(days=r.randint(0, 30))
                if camp < R and r.random() < 0.7 and self.ativo_em(c, camp):
                    self.add(
                        "cadastro.vacinacao_colaborador",
                        id_vacinacao=self.novo_id("vacina"),
                        id_colaborador=idc,
                        vacina="Influenza",
                        dose="Dose anual",
                        data_aplicacao=camp,
                        data_proxima=somar_meses(camp, 12),
                    )
            if r.random() < 0.4:
                base = c["data_admissao"] + timedelta(days=r.randint(5, 60))
                for k, dose in enumerate(["1ª dose", "2ª dose", "3ª dose"]):
                    dd = base + timedelta(days=[0, 30, 180][k])
                    if dd < R:
                        self.add(
                            "cadastro.vacinacao_colaborador",
                            id_vacinacao=self.novo_id("vacina"),
                            id_colaborador=idc,
                            vacina="Hepatite B",
                            dose=dose,
                            data_aplicacao=dd,
                            data_proxima=None,
                        )
            # Treinamentos obrigatórios do cargo
            for idt in self.trein_cargo[c["id_cargo"]]:
                val = self.trein_validade[idt]
                d = c["data_admissao"] + timedelta(days=r.randint(0, 10))
                realizacoes = [d]
                while val and somar_meses(d, val) <= fim_v:
                    d = somar_meses(d, val) - timedelta(days=r.randint(0, 20))
                    realizacoes.append(d)
                if (
                    val
                    and idc > RESERVADOS_ATE
                    and r.random() < 0.06
                    and len(realizacoes) > 1
                    and c["situacao"] == "ATIVO"
                ):
                    realizacoes.pop()  # renovação atrasada → vencido
                for d in realizacoes[-2:]:
                    self.add(
                        "cadastro.colaborador_treinamento",
                        id_colaborador_treinamento=self.novo_id("trein"),
                        id_colaborador=idc,
                        id_treinamento=idt,
                        data_realizacao=d,
                        data_vencimento=somar_meses(d, val) if val else None,
                    )
        _ = sem_retorno  # o colaborador 82 não recebe exame de retorno (padrão A3.6)

    def epis(self) -> None:
        R, r = self.R, self.rng
        nunca = set(PADROES["A3.4_epi_nunca_entregue"])
        vencida = set(PADROES["A3.4_epi_troca_vencida"])
        for c in self.ativos:
            idc = c["id_colaborador"]
            for n, ide in enumerate(self.epis_cargo[c["id_cargo"]]):
                vida = self.epi_vida[ide]
                if idc in nunca and n == 0:
                    continue
                ultima = R - timedelta(days=r.randint(0, vida - 1))
                if idc in vencida and n == 0:
                    ultima = R - timedelta(days=vida + r.randint(5, 40))
                entregas = [ultima]
                limite = max(c["data_admissao"], R - timedelta(days=365 * 2))
                d = ultima - timedelta(days=vida)
                while d >= limite and len(entregas) < 6:
                    entregas.append(d)
                    d -= timedelta(days=vida)
                for d in entregas:
                    self.add(
                        "apoio.entrega_epi",
                        id_entrega_epi=self.novo_id("entrega_epi"),
                        id_colaborador=idc,
                        id_epi=ide,
                        data_entrega=d,
                        data_troca_prevista=d + timedelta(days=vida),
                        quantidade=1,
                    )
        # Solicitações de EPI
        for _ in range(25):
            c = r.choice([c for c in self.ativos if c["id_colaborador"] > RESERVADOS_ATE])
            aberta = self.agora - timedelta(days=r.randint(10, 180), hours=r.randint(0, 8))
            self.add(
                "apoio.solicitacao_epi",
                id_solicitacao=self.novo_id("solic"),
                id_colaborador=c["id_colaborador"],
                id_epi=r.choice(self.epis_cargo[c["id_cargo"]]),
                motivo=r.choice(["AVARIA", "AVARIA", "PERDA", "TAMANHO"]),
                descricao="Relato pelo chat do SinergIA",
                status=r.choice(["ATENDIDA"] * 9 + ["CANCELADA"]),
                aberta_em=aberta,
                atendida_em=aberta + timedelta(hours=r.randint(4, 60)),
            )
        self.plantado["A3.4_solicitacoes"] = []
        for idc, horas in zip(PADROES["A3.4_solicitacao_parada"], [26, 50, 75], strict=True):
            c = self.colab[idc]
            ids = self.novo_id("solic")
            self.add(
                "apoio.solicitacao_epi",
                id_solicitacao=ids,
                id_colaborador=idc,
                id_epi=self.epis_cargo[c["id_cargo"]][0],
                motivo="AVARIA",
                descricao="Luva rasgou durante o turno",
                status="ABERTA",
                aberta_em=self.agora - timedelta(hours=horas),
                atendida_em=None,
            )
            self.plantado["A3.4_solicitacoes"].append(ids)

    # ------------------------------------------------------------------ benefícios e bem-estar
    def beneficios_bem_estar(self) -> None:
        R, r = self.R, self.rng
        for c in self.colab.values():
            for nome, (_, _, _, eleg, adesao) in cat.BENEFICIOS.items():
                if eleg == "Com dependentes" and c["dependentes"] == 0:
                    continue
                if r.random() < adesao:
                    ini = c["data_admissao"] + timedelta(days=r.randint(0, 120))
                    if ini >= R:
                        continue
                    cancel = c["data_desligamento"] or (
                        R - timedelta(days=r.randint(5, 200)) if r.random() < 0.04 else None
                    )
                    if cancel and cancel <= ini:
                        cancel = None
                    self.add(
                        "cadastro.colaborador_beneficio",
                        id_colaborador=c["id_colaborador"],
                        id_beneficio=self.benef_id[nome],
                        aderido_em=ini,
                        cancelado_em=cancel,
                    )
        for i, (nome, desc, dur, inter) in enumerate(cat.TIPOS_PAUSA, 1):
            self.add(
                "bem_estar.tipo_pausa",
                id_tipo_pausa=i,
                nome=nome,
                descricao=desc,
                duracao_min=dur,
                intervalo_min=inter,
            )
        for c in self.ativos:
            if r.random() < 0.4:
                tipos = sorted(r.sample(range(1, len(cat.TIPOS_PAUSA) + 1), r.randint(1, 3)))
                self.add(
                    "bem_estar.preferencia_pausa",
                    id_colaborador=c["id_colaborador"],
                    ativo=r.random() < 0.9,
                    intervalo_min=r.choice([60, 90, 120, 180]),
                    tipos=tipos,
                    atualizado_em=dt(R - timedelta(days=r.randint(1, 90))),
                )
        prefs = self.t["bem_estar.preferencia_pausa"]
        for k in range(1, 4):
            d = R - timedelta(days=k)
            if not self.cal.util(d):
                continue
            for p in prefs:
                if not p["ativo"]:
                    continue
                c = self.colab[p["id_colaborador"]]
                hora = (datetime.combine(d, c["jornada_inicio"]) + timedelta(hours=2)).replace(tzinfo=FUSO)
                tp = p["tipos"][0]
                self.add(
                    "bem_estar.lembrete",
                    id_lembrete=self.novo_id("lembrete"),
                    id_colaborador=c["id_colaborador"],
                    id_tipo_pausa=tp,
                    agendado_para=hora,
                    chave_origem=f"pausa:{c['id_colaborador']}:{hora.isoformat()}",
                    texto=f"Hora da pausa: {cat.TIPOS_PAUSA[tp - 1][0].lower()}.",
                    criado_em=hora - timedelta(minutes=15),
                )
        comp = R.replace(day=1)
        nomes = list(cat.BENEFICIOS)
        for c in r.sample(self.ativos, 120):
            escolhidos = r.sample(nomes, 3)
            probs = sorted([round(r.uniform(0.35, 0.95), 3) for _ in range(3)], reverse=True)
            for pos, (nome, p) in enumerate(zip(escolhidos, probs, strict=True), 1):
                resp = r.choices([None, "ACEITA", "RECUSADA"], [0.6, 0.25, 0.15])[0]
                self.add(
                    "bem_estar.recomendacao_beneficio",
                    id_recomendacao=self.novo_id("recom"),
                    id_colaborador=c["id_colaborador"],
                    id_beneficio=self.benef_id[nome],
                    competencia=comp,
                    posicao=pos,
                    probabilidade=p,
                    explicacao=f"Colaboradores com perfil parecido costumam aproveitar: {nome.lower()}.",
                    resposta=resp,
                    respondido_em=dt(R - timedelta(days=r.randint(0, 10))) if resp else None,
                )

    # ------------------------------------------------------------------ alertas e avisos (apoio)
    def alerta(
        self,
        codigo,
        escopo,
        motivo,
        prioridade,
        destino,
        chave,
        *,
        idc=None,
        id_setor=None,
        metrica=None,
        status="ABERTO",
        criado=None,
        historico=(),
    ):
        ida = self.novo_id("alerta")
        criado = criado or self.agora - timedelta(hours=self.rng.randint(1, 20))
        mn, mv, me = metrica or (None, None, None)
        self.add(
            "apoio.alerta",
            id_alerta=ida,
            codigo=codigo,
            escopo=escopo,
            id_colaborador=idc,
            id_setor=id_setor,
            motivo=motivo,
            metrica_nome=mn,
            metrica_valor=mv,
            metrica_esperado=me,
            prioridade=prioridade,
            destino=destino,
            status=status,
            chave_dedup=chave,
            criado_em=criado,
            atualizado_em=criado,
        )
        de = "ABERTO"
        t = criado
        for para in historico:
            t = t + timedelta(hours=self.rng.randint(2, 30))
            self.add(
                "apoio.alerta_historico",
                id_alerta_historico=self.novo_id("alerta_hist"),
                id_alerta=ida,
                status_de=de,
                status_para=para,
                quem=self.rng.choice(["rh", "tst"]),
                observacao="Tratado pela equipe",
                ocorrido_em=t,
            )
            de = para
        return ida

    def alertas(self) -> None:
        R = self.R
        at = {a["id_atestado"]: a for a in self.t["afastamento.atestado"]}
        for ida in self.plantado["A3.1"]:
            a = at[ida]
            self.alerta(
                "A3.1",
                "COLABORADOR",
                f"Ponto registrado durante o afastamento (atestado nº {ida}, {br(a['inicio'])} a {br(a['fim'])}).",
                "ALTA",
                "RH",
                f"A3.1:atestado:{ida}",
                idc=a["id_colaborador"],
                metrica=("marcacoes_no_periodo", 3, 0),
            )
        soldagem = self.setor_id["Soldagem"]
        self.alerta(
            "A3.2",
            "SETOR",
            "4 atestados no setor Soldagem nos últimos 7 dias.",
            "MEDIA",
            "SESMT",
            f"A3.2:setor:{soldagem}:{R.isoformat()}",
            id_setor=soldagem,
            metrica=("atestados_7_dias", 4, 3),
        )
        per = {
            p["id_colaborador"]: p
            for p in self.t["cadastro.periodo_aquisitivo"]
            if p["id_colaborador"] in PADROES["A3.3_concessivo_vencendo"] and p["limite_concessivo"] > R
        }
        for idc in PADROES["A3.3_concessivo_vencendo"]:
            p = per[idc]
            dias = (p["limite_concessivo"] - R).days
            self.alerta(
                "A3.3",
                "COLABORADOR",
                f"Período concessivo vence em {dias} dias ({br(p['limite_concessivo'])}) sem férias marcadas.",
                "ALTA" if dias < 30 else "MEDIA",
                "RH",
                f"A3.3:periodo:{p['id_periodo']}",
                idc=idc,
                metrica=("dias_para_vencer", dias, 60),
            )
        info = self.resumo["A3.3_setor_ferias"]
        exped = self.setor_id[PADROES["A3.3_setor_ferias"]]
        pct = round(100 * info["em_ferias_mes_seguinte"] / info["membros"], 1)
        self.alerta(
            "A3.3",
            "SETOR",
            f"{pct}% do setor Expedição de férias no mês que vem.",
            "MEDIA",
            "GESTOR",
            f"A3.3:setor:{exped}:{somar_meses(R.replace(day=1), 1).isoformat()}",
            id_setor=exped,
            metrica=("pct_ferias", pct, 30),
        )
        epi_nome = {e["id_epi"]: e["nome"] for e in self.t["cadastro.epi"]}
        for idc in PADROES["A3.4_epi_nunca_entregue"] + PADROES["A3.4_epi_troca_vencida"]:
            ide = self.epis_cargo[self.colab[idc]["id_cargo"]][0]
            nunca = idc in PADROES["A3.4_epi_nunca_entregue"]
            self.alerta(
                "A3.4",
                "COLABORADOR",
                f"{epi_nome[ide]}: {'nunca entregue' if nunca else 'troca vencida'}.",
                "MEDIA",
                "TST",
                f"A3.4:epi:{idc}:{ide}",
                idc=idc,
            )
        for ide in PADROES["A3.4_ca_vencendo"]:
            self.alerta(
                "A3.4",
                "EMPRESA",
                f"CA do EPI {epi_nome[ide]} vence em breve.",
                "MEDIA",
                "TST",
                f"A3.4:ca:{ide}",
            )
        horas_paradas = {}
        for ids in self.plantado["A3.4_solicitacoes"]:
            s = next(s for s in self.t["apoio.solicitacao_epi"] if s["id_solicitacao"] == ids)
            horas_paradas[ids] = (self.agora - s["aberta_em"]).total_seconds() / 3600
        for k, (ids, h) in enumerate(horas_paradas.items()):
            s = next(s for s in self.t["apoio.solicitacao_epi"] if s["id_solicitacao"] == ids)
            # As duas mais antigas são também os "alertas sem resposta há mais de 48 h" (A3.7).
            criado = self.agora - timedelta(hours=[2, 49, 72][k])
            self.alerta(
                "A3.4",
                "COLABORADOR",
                f"Solicitação de EPI nº {ids} parada há {int(h)} h.",
                "ALTA",
                "TST",
                f"A3.4:solicitacao:{ids}",
                idc=s["id_colaborador"],
                metrica=("horas_parada", int(h), 24),
                criado=criado,
            )
        self.plantado["A3.7"] = [
            a["id_alerta"]
            for a in self.t["apoio.alerta"]
            if a["criado_em"] < self.agora - timedelta(hours=48)
        ]
        for ida in self.plantado["A3.5"]:
            a = at[ida]
            self.alerta(
                "A3.5",
                "COLABORADOR",
                f"Original do atestado nº {ida} não entregue (prazo {br(a['prazo_entrega_original'])}).",
                "MEDIA",
                "RH",
                f"A3.5:atestado:{ida}",
                idc=a["id_colaborador"],
            )
        a = at[self.plantado["A3.6_16_dias"][0]]
        self.alerta(
            "A3.6",
            "COLABORADOR",
            f"Afastamento passou do 16º dia (desde {br(a['inicio'])}): encaminhar ao INSS.",
            "CRITICA",
            "RH",
            f"A3.6:16dias:{a['id_atestado']}",
            idc=a["id_colaborador"],
            metrica=("dias_afastado", (R - a["inicio"]).days + 1, 15),
        )
        a = at[self.plantado["A3.6_retorno"][0]]
        self.alerta(
            "A3.6",
            "COLABORADOR",
            f"Retorno após 30 dias de afastamento sem exame de retorno ao trabalho (fim {br(a['fim'])}).",
            "ALTA",
            "SESMT",
            f"A3.6:retorno:{a['id_atestado']}",
            idc=a["id_colaborador"],
        )
        antigo = self.plantado["A3.7"][-1]
        self.alerta(
            "A3.7",
            "EMPRESA",
            f"Alerta nº {antigo} sem resposta há mais de 48 h.",
            "ALTA",
            "RH",
            f"A3.7:alerta:{antigo}",
            criado=self.agora - timedelta(hours=1),
        )
        # Histórico resolvido
        r = self.rng
        for k in range(25):
            codigo = r.choice(["A3.1", "A3.2", "A3.3", "A3.4", "A3.5", "A3.6"])
            c = r.choice([c for c in self.ativos if c["id_colaborador"] > RESERVADOS_ATE])
            fim = r.choice(["RESOLVIDO"] * 4 + ["DESCARTADO"])
            self.alerta(
                codigo,
                "COLABORADOR",
                "Alerta antigo já tratado.",
                r.choice(["BAIXA", "MEDIA"]),
                r.choice(["RH", "TST", "SESMT"]),
                f"historico:{k}",
                idc=c["id_colaborador"],
                status=fim,
                criado=self.agora - timedelta(days=r.randint(20, 300)),
                historico=("EM_ANALISE", fim),
            )
        # Avisos (antes do prazo)
        for k in range(60):
            c = r.choice([c for c in self.ativos if c["id_colaborador"] > RESERVADOS_ATE])
            tipo, titulo = r.choice(
                [
                    ("exame_vencendo", "Seu exame periódico vence em breve"),
                    ("epi_troca", "Está na hora de trocar um EPI"),
                    ("original_prazo", "Entregue o original do atestado"),
                ]
            )
            prazo = R + timedelta(days=r.randint(1, 30))
            self.add(
                "apoio.aviso",
                id_aviso=self.novo_id("aviso"),
                id_colaborador=c["id_colaborador"],
                tipo=tipo,
                prazo=prazo,
                chave_dedup=f"{tipo}:{c['id_colaborador']}:{prazo.isoformat()}:{k}",
                titulo=titulo,
                texto=f"Prazo: {br(prazo)}.",
                criado_em=self.agora - timedelta(days=r.randint(0, 20)),
            )

    # ------------------------------------------------------------------ histórico do A0
    def historico_a0(self, pasta_arquivos: str | None) -> None:
        from .historico_a0 import HistoricoA0

        HistoricoA0(self, pasta_arquivos).gerar()

    # ------------------------------------------------------------------ tudo
    def gerar(self, senha_hash: str, pasta_arquivos: str | None) -> list[tuple]:
        self.estrutura()
        self.pessoas()
        self.usuarios(senha_hash)
        self.ferias()
        self.profissionais()
        self.atestados_plantados()
        self.historico_a0(pasta_arquivos)  # cria os atestados dos casos antes dos aleatórios
        self.atestados_naturais()
        ponto = self.ponto()
        self.sst()
        self.epis()
        self.beneficios_bem_estar()
        self.alertas()
        self.resumo["plantados"] = {k: v for k, v in self.plantado.items()}
        self.resumo["sem_acento_ok"] = sem_acento("ç") == "c"
        return ponto
