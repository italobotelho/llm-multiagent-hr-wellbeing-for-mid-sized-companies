"""Extrator estruturado e conversador LangChain + Groq do Agente 1.

Implementa a Task 1A.3 alinhada à ``Documentação - SinergIA v2.2.docx``
(Seção 5.3 e Anexos A, C.2, D.2, E.2, F e G):

- ``obter_cliente_llm``: instancia e cacheia ``ChatGroq`` uma única vez por
  configuração (Anexo C.2).
- ``MockLLM``: cliente determinístico injetável para testes de contrato offline
  (Anexo F).
- ``extrair_atestado_via_llm``: converte ``ResultadoOCR`` ou texto bruto em
  ``(AtestadoExtraido, DecisaoAgente)``, aplicando o limiar ``0.8`` e a
  Política de CID.
- ``analisar_conversa_atestado``: interpreta mensagens em ``a1.conversar`` e
  retorna ``(AnaliseConversaA1, DecisaoAgente)``.
"""

from __future__ import annotations

import logging
import re
import threading
import time
import unicodedata
from collections.abc import Callable, Sequence
from datetime import date, timedelta
from functools import lru_cache
from typing import Any

from langchain_groq import ChatGroq
from pydantic import BaseModel, ValidationError

from sinergia.agentes.a1_recepcao.config import A1Config, obter_config_a1
from sinergia.agentes.a1_recepcao.prompts import (
    AnaliseConversaA1,
    construir_mensagens_conversar,
    construir_mensagens_extracao,
)
from sinergia.agentes.a1_recepcao.schemas import (
    AtestadoExtraido,
    DecisaoAgente,
    PeriodoAfastamento,
    ProfissionalExtraido,
    RegistroInicialCaso,
    ResultadoOCR,
)

_LOGGER = logging.getLogger(__name__)
_LIMIAR_OCR_ILEGIVEL = 0.30
_CONFIANCA_PADRAO_EXTRATOR = 0.92

_RE_OCR_TAG = re.compile(r"<texto_ocr>\s*(.*?)\s*</texto_ocr>", re.DOTALL | re.IGNORECASE)
_RE_MSG_TAG = re.compile(
    r"<mensagem_colaborador>\s*(.*?)\s*</mensagem_colaborador>",
    re.DOTALL | re.IGNORECASE,
)
_RE_DATA_BR = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
_RE_DATA_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_RE_DATA_ISO_OU_BR = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b")
_RE_DATA_EMISSAO = re.compile(
    r"\b(?:data\s+de\s+)?emiss[aã]o\s*:\s*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b",
    re.IGNORECASE,
)
_RE_DATA_EXTENSO = re.compile(
    r"\b(\d{1,2})\s+de\s+(janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\s+de\s+(\d{4})\b",
    re.IGNORECASE,
)
_MESES_PT = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "março": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}
_RE_INTERVALO_BR = re.compile(
    r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\s*(?:a|at[eé]|-)\s*"
    r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)
_RE_DIAS = re.compile(r"\b(\d{1,3})\s*(?:\([^)]+\)\s*)?dias?\b", re.IGNORECASE)
_RE_CONSELHO = re.compile(
    r"\b(CRM|CRO|CRP)\s*[/\-\s]?\s*([A-Z]{2})?\s*[/\-\s:]?\s*(\d{3,10})\s*(?:[/\-\s]?\s*([A-Z]{2}))?",
    re.IGNORECASE,
)
_RE_CID = re.compile(
    r"\bCID(?:-1[01])?\s*[:\-]?\s*([1-9A-Z][A-Z0-9]{2,3}(?:\.[A-Z0-9]{1,2})?)\b",
    re.IGNORECASE,
)
_RE_CONTATO = re.compile(
    r"(telefone|celular|whatsapp|e-?mail|@|\(\d{2}\)\s*\d{4,5}[-\s]?\d{4})",
    re.IGNORECASE,
)
_RE_MUNICIPIO_UF = re.compile(
    r"(?:^|\n|,)\s*([A-ZÀ-Ú][A-Za-zÀ-ú\s]{2,40}?)\s*[-/]\s*"
    r"(?:AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RO|RR|RS|SC|SP|SE|TO)\b"
)


def _extrair_texto_mensagens(mensagens: Any) -> tuple[str, str]:
    """Separa o conteúdo de sistema e de usuário a partir de mensagens LangChain."""
    sistema: list[str] = []
    humano: list[str] = []
    if isinstance(mensagens, str):
        return "", mensagens

    if isinstance(mensagens, Sequence):
        for item in mensagens:
            if isinstance(item, tuple) and len(item) >= 2:
                role, content = str(item[0]).lower(), str(item[1])
            elif hasattr(item, "type") and hasattr(item, "content"):
                role, content = str(item.type).lower(), str(item.content)
            else:
                role, content = "human", str(item)
            if role == "system":
                sistema.append(content)
            else:
                humano.append(content)
    return "\n".join(sistema), "\n".join(humano)


def _extrair_atestado_deterministico(mensagens: Any) -> AtestadoExtraido:
    """Heurística offline determinística usada por `MockLLM` quando não há callback."""
    sistema, humano = _extrair_texto_mensagens(mensagens)
    match_ocr = _RE_OCR_TAG.search(humano)
    texto_ocr = match_ocr.group(1).strip() if match_ocr else humano.strip()

    if not texto_ocr or "[TEXTO OCR VAZIO" in texto_ocr.upper() or "ILEGIVEL" in texto_ocr.upper():
        return AtestadoExtraido(legibilidade="ilegivel")

    extrair_cid = "POLITICA_EXTRAIR_CID=false" not in sistema

    def converter_data(valor: str) -> date | None:
        try:
            iso = _RE_DATA_ISO.fullmatch(valor)
            if iso:
                ano_s, mes_s, dia_s = iso.groups()
            else:
                br = _RE_DATA_BR.fullmatch(valor)
                if not br:
                    return None
                dia_s, mes_s, ano_s = br.groups()
            return date(int(ano_s), int(mes_s), int(dia_s))
        except ValueError:
            return None

    datas = [
        data for bruto in _RE_DATA_ISO_OU_BR.findall(texto_ocr) if (data := converter_data(bruto)) is not None
    ]

    inicio: date | None = datas[0] if datas else None
    fim: date | None = None
    match_intervalo = _RE_INTERVALO_BR.search(texto_ocr)
    if match_intervalo:
        inicio = converter_data(match_intervalo.group(1))
        fim = converter_data(match_intervalo.group(2))
    elif inicio is not None:
        match_dias = _RE_DIAS.search(texto_ocr)
        if match_dias:
            qtd_dias = int(match_dias.group(1))
            fim = inicio + timedelta(days=max(qtd_dias, 1) - 1)
        elif len(datas) >= 2 and datas[1] > datas[0]:
            fim = datas[1]
        else:
            fim = inicio

    data_emissao: date | None = None
    match_emissao = _RE_DATA_EMISSAO.search(texto_ocr)
    if match_emissao:
        data_emissao = converter_data(match_emissao.group(1))
    match_extenso = _RE_DATA_EXTENSO.search(texto_ocr)
    if data_emissao is None and match_extenso:
        mes_num = _MESES_PT.get(match_extenso.group(2).lower())
        if mes_num is not None:
            try:
                data_emissao = date(
                    int(match_extenso.group(3)),
                    mes_num,
                    int(match_extenso.group(1)),
                )
            except ValueError:
                data_emissao = None
    if data_emissao is None:
        if match_intervalo and datas and datas[-1] == fim:
            data_emissao = inicio
        else:
            data_emissao = datas[-1] if datas else inicio

    conselho = numero = uf = nome_prof = None
    match_prof = _RE_CONSELHO.search(texto_ocr)
    if match_prof:
        conselho = match_prof.group(1).upper()
        uf_antes, numero, uf_depois = match_prof.group(2), match_prof.group(3), match_prof.group(4)
        uf_bruta = uf_antes or uf_depois
        uf = uf_bruta.upper() if uf_bruta else None

    match_prof_nome = re.search(
        r"\b(Dr\.?|Dra\.?)\s+([A-ZÀ-Ú][a-zà-ú]+(?:\s+(?:da|de|do|das|dos|[A-ZÀ-Ú][a-zà-ú]+))+)"
        r"(?=\s*[-–\n,]|\s+(?:CRM|CRO|CRP)\b|$)",
        texto_ocr,
    )
    if match_prof_nome:
        prefixo = match_prof_nome.group(1).rstrip(".")
        sobrenomes = " ".join(match_prof_nome.group(2).split())
        nome_prof = f"{prefixo}. {sobrenomes}"

    cid = None
    if extrair_cid:
        match_cid = _RE_CID.search(texto_ocr)
        if match_cid:
            bruto = match_cid.group(1).upper()
            partes = bruto.split(".", 1)
            base = partes[0]
            if len(base) == 3:
                base = base[0] + base[1:].replace("O", "0").replace("I", "1")
                if len(partes) == 2:
                    decimal = partes[1].replace("O", "0").replace("I", "1")
                    cid = f"{base}.{decimal}"
                else:
                    cid = base
            else:
                cid = f"{base}.{partes[1]}" if len(partes) == 2 else base

    nome_paciente = None
    match_nome = re.search(
        r"\bpaciente(?:[ \t]*\([^\r\n:)]*\))?[ \t]*:[ \t]*([^\r\n,;]+)",
        texto_ocr,
        re.IGNORECASE,
    )
    if not match_nome:
        match_nome = re.search(
            r"(?:Sra?\.|paciente)\s+"
            r"([A-ZÀ-Ú][a-zà-ú]+(?:\s+(?:da|de|do|das|dos|[A-ZÀ-Ú][a-zà-ú]+))+?)"
            r"(?=\s+necessita|\s*,|\s*\n|$)",
            texto_ocr,
            re.IGNORECASE,
        )
    if match_nome:
        nome_paciente = match_nome.group(1).strip()

    texto_lower = texto_ocr.lower()
    tipo_documento = (
        "declaracao_comparecimento"
        if ("declara" in texto_lower and "comparecimento" in texto_lower)
        else "atestado_medico"
    )

    municipio = None
    for linha in texto_ocr.splitlines():
        if re.search(r"\b(CRM|CRO|CRP)\b", linha, re.IGNORECASE):
            continue
        match_mun = _RE_MUNICIPIO_UF.search(linha)
        if match_mun:
            candidato = " ".join(match_mun.group(1).split()).strip(" -/,.")
            if candidato and not re.match(r"^(?:dr|dra)\b", candidato, re.IGNORECASE):
                municipio = candidato
                break
    if municipio:
        sem_acento = "".join(
            ch for ch in unicodedata.normalize("NFKD", municipio) if not unicodedata.combining(ch)
        )
        if sem_acento.lower() == "sao paulo":
            municipio = "São Paulo"
    if municipio is None:
        if "campinas" in texto_lower:
            municipio = "Campinas"
        elif "são paulo" in texto_lower or "sao paulo" in texto_lower:
            municipio = "São Paulo"

    return AtestadoExtraido(
        tipo_documento=tipo_documento,
        legibilidade="ok",
        nome_no_documento=nome_paciente,
        periodo=PeriodoAfastamento(inicio=inicio, fim=fim),
        data_emissao=data_emissao,
        profissional=ProfissionalExtraido(
            conselho=conselho,
            numero=numero,
            uf=uf,
            nome=nome_prof,
        ),
        cid=cid,
        municipio=municipio,
        confianca_campos={
            "nome_no_documento": 0.96 if nome_paciente else 0.0,
            "periodo.inicio": 0.96 if inicio else 0.0,
            "periodo.fim": 0.95 if fim else 0.0,
            "data_emissao": 0.95 if data_emissao else 0.0,
            "profissional.conselho": 0.97 if conselho else 0.0,
            "profissional.numero": 0.97 if numero else 0.0,
            "profissional.uf": 0.97 if uf else 0.0,
            **({"profissional.nome": 0.95} if nome_prof else {}),
            "cid": 0.95 if cid else 1.0,
            "municipio": 0.94 if municipio else 0.0,
        },
    )


def _analisar_conversa_deterministica(mensagens: Any) -> AnaliseConversaA1:
    """Heurística offline determinística usada por `MockLLM` para `a1.conversar`."""
    _, humano = _extrair_texto_mensagens(mensagens)
    match_msg = _RE_MSG_TAG.search(humano)
    msg_colaborador = match_msg.group(1).strip() if match_msg else humano.strip()

    match_nome = re.search(r"Primeiro nome do colaborador:\s*([^\n]+)", humano)
    primeiro_nome = match_nome.group(1).strip() if match_nome else None
    tem_doc = "Documento já anexado (`tem_documento`): sim" in humano
    alterou_contato = bool(_RE_CONTATO.search(msg_colaborador))

    faltando = [] if tem_doc else ["arquivo"]
    saudacao = f"Entendi, {primeiro_nome}." if primeiro_nome else "Entendi."

    if alterou_contato:
        texto_resp = f"{saudacao} Vou encaminhar ao RH o pedido de atualização do seu contato."
        if not tem_doc:
            texto_resp += " Quando puder, envie também uma foto ou PDF do atestado."
        motivo = (
            "solicitacao de alteracao de contato e falta o arquivo"
            if not tem_doc
            else "solicitacao de alteracao de contato"
        )
    elif not tem_doc:
        texto_resp = f"{saudacao} Pode me enviar uma foto do atestado?"
        motivo = "falta o arquivo"
    else:
        texto_resp = f"{saudacao} Já recebi seu documento e vou prosseguir com a análise."
        motivo = "documento ja anexado"

    return AnaliseConversaA1(
        faltando=faltando,
        texto_resposta=texto_resp,
        motivo=motivo,
        confianca=0.95,
        solicitou_alteracao_contato=alterou_contato,
    )


class _RunnableEstruturadoMock[TModel: BaseModel]:
    """Adapter compatível com `.invoke()` retornado por `MockLLM.with_structured_output`."""

    def __init__(
        self,
        schema: type[TModel],
        mock_llm: MockLLM,
    ) -> None:
        self._schema = schema
        self._mock_llm = mock_llm

    def invoke(self, mensagens: Any, **_kwargs: Any) -> TModel:
        if issubclass(self._schema, AtestadoExtraido):
            handler = self._mock_llm.extracao_padrao
            if callable(handler):
                res = handler(mensagens)
            elif handler is not None:
                res = handler.model_copy(deep=True)
            else:
                res = _extrair_atestado_deterministico(mensagens)
            return self._schema.model_validate(res)

        if issubclass(self._schema, AnaliseConversaA1):
            handler = self._mock_llm.conversa_padrao
            if callable(handler):
                res = handler(mensagens)
            elif handler is not None:
                res = handler.model_copy(deep=True)
            else:
                res = _analisar_conversa_deterministica(mensagens)
            return self._schema.model_validate(res)

        raise TypeError(f"Schema não suportado pelo MockLLM: {self._schema!r}")


class MockLLM:
    """Cliente LLM injetável para testes offline e contratos do Anexo F."""

    def __init__(
        self,
        *,
        nome_modelo: str = "mock/sinergia-a1",
        extracao_padrao: AtestadoExtraido | Callable[[Any], AtestadoExtraido] | None = None,
        conversa_padrao: AnaliseConversaA1 | Callable[[Any], AnaliseConversaA1] | None = None,
    ) -> None:
        self.nome_modelo = nome_modelo
        self.extracao_padrao = extracao_padrao
        self.conversa_padrao = conversa_padrao
        self.chamadas: int = 0

    def with_structured_output[TModel: BaseModel](
        self,
        schema: type[TModel],
        **_kwargs: Any,
    ) -> _RunnableEstruturadoMock[TModel]:
        """Retorna um runnable compatível com LangChain para o `schema` informado."""
        outer = self

        class _CountingRunnable(_RunnableEstruturadoMock[TModel]):
            def invoke(self, mensagens: Any, **kw: Any) -> TModel:
                outer.chamadas += 1
                return super().invoke(mensagens, **kw)

        return _CountingRunnable(schema, self)


@lru_cache(maxsize=12)
def _criar_chat_groq_cacheado(
    modelo: str,
    api_key: str,
    temperature: float,
    timeout: float,
) -> ChatGroq:
    """Cria e reutiliza o cliente `ChatGroq` uma única vez por configuração (Anexo C.2)."""
    return ChatGroq(
        model=modelo,
        api_key=api_key,
        temperature=temperature,
        timeout=timeout,
        max_retries=0,
    )


_COOLDOWN_429_SEGUNDOS = 45.0
_COOLDOWN_LOCK = threading.Lock()
_COOLDOWN_429: dict[str, float] = {}
_REGEX_THINK = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)


def limpar_cooldowns() -> None:
    """Limpa a janela de cooldown 429 no extrator do A1."""
    with _COOLDOWN_LOCK:
        _COOLDOWN_429.clear()


def _em_cooldown(modelo: str) -> bool:
    agora = time.monotonic()
    with _COOLDOWN_LOCK:
        expira = _COOLDOWN_429.get(modelo)
        if expira is None:
            return False
        if agora >= expira:
            _COOLDOWN_429.pop(modelo, None)
            return False
        return True


def _marcar_cooldown_429(modelo: str, segundos: float = _COOLDOWN_429_SEGUNDOS) -> None:
    with _COOLDOWN_LOCK:
        _COOLDOWN_429[modelo] = time.monotonic() + max(1.0, segundos)


def _eh_erro_429(exc: Exception) -> bool:
    status_code = getattr(exc, "status_code", None)
    if status_code == 429:
        return True
    msg = f"{type(exc).__name__} {exc}".lower()
    return any(tok in msg for tok in ("429", "rate limit", "rate_limit", "too many requests", "tpm", "quota"))


def _cascata_modelos(cfg: A1Config) -> list[str]:
    brutos = [cfg.llm_model, *cfg.llm_modelos_fallback]
    vistos: list[str] = []
    for m in brutos:
        limpo = m.strip()
        if limpo and limpo not in vistos:
            vistos.append(limpo)
    return vistos


def _limpar_think(texto: str) -> str:
    return _REGEX_THINK.sub("", texto or "").strip()


def _invocar_com_cascata[TModel: BaseModel](
    schema: type[TModel],
    mensagens: list[tuple[str, str]],
    *,
    llm: Any | None,
    cfg: A1Config,
) -> tuple[TModel, str, str | None]:
    """Executa saída estruturada; se `llm is None`, aplica cascata de modelos com cooldown 429."""
    if llm is not None:
        return _invocar_estruturado(llm, schema, mensagens), _obter_nome_modelo(llm, cfg), None

    cascata = _cascata_modelos(cfg)
    elegiveis = [m for m in cascata if not _em_cooldown(m)]
    if not elegiveis:
        raise RuntimeError("todos os modelos do A1 estão em cooldown 429")

    prazo_total = time.monotonic() + 32.0
    orcamentos = (15.0, 10.0, 7.0)
    falhas: list[str] = []
    ultimo_erro: Exception | None = None

    for idx, modelo in enumerate(elegiveis):
        restante = prazo_total - time.monotonic()
        if restante <= 0.25:
            falhas.append("orcamento_tempo_esgotado")
            break
        timeout_etapa = min(
            float(cfg.llm_timeout_segundos), orcamentos[min(idx, len(orcamentos) - 1)], restante
        )
        try:
            cliente = obter_cliente_llm(config=cfg, modelo=modelo, timeout=timeout_etapa)
            res = _invocar_estruturado(cliente, schema, mensagens)
            motivo_fb = "; ".join(falhas) if falhas else None
            if motivo_fb:
                _LOGGER.warning("A1 fallback LLM: %s assumiu apos (%s)", modelo, motivo_fb)
            return res, modelo, motivo_fb
        except Exception as exc:
            ultimo_erro = exc
            if _eh_erro_429(exc):
                _marcar_cooldown_429(modelo)
            falhas.append(f"{modelo}:{type(exc).__name__}")
            _LOGGER.warning("Falha no A1 LLM (%s): %s", modelo, type(exc).__name__)
            continue

    raise RuntimeError(f"Cascata LLM do A1 esgotada: {'; '.join(falhas)}") from ultimo_erro


def obter_cliente_llm(
    *,
    config: A1Config | None = None,
    modelo: str | None = None,
    api_key: str | None = None,
    temperature: float = 0.0,
    timeout: float | None = None,
) -> ChatGroq:
    """Retorna o cliente `ChatGroq` cacheado para o Agente A1."""
    cfg = config or obter_config_a1()
    modelo_final = (modelo or cfg.llm_model).strip()
    chave_final = (api_key if api_key is not None else cfg.groq_api_key).strip()
    timeout_final = float(cfg.llm_timeout_segundos if timeout is None else timeout)
    if not chave_final:
        raise ValueError(
            "GROQ_API_KEY não configurada no ambiente/.env. "
            "Configure a chave ou injete um MockLLM para testes offline."
        )
    return _criar_chat_groq_cacheado(modelo_final, chave_final, float(temperature), timeout_final)


def _obter_nome_modelo(llm: Any, config: A1Config) -> str:
    for attr in ("model_name", "model", "nome_modelo"):
        valor = getattr(llm, attr, None)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    return config.llm_model


def _erro_rejeicao_schema_estruturado(exc: Exception) -> bool:
    """Identifica falhas ligadas ao formato estruturado, sem mascarar auth/quota/rede."""
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return False

    status_code = getattr(exc, "status_code", None)
    if status_code in {401, 403, 404, 429, 500, 502, 503, 504}:
        return False

    mensagem = str(exc).lower()
    indicadores_nao_schema = (
        "unauthorized",
        "invalid api key",
        "authentication",
        "rate limit",
        "too many requests",
        "timeout",
        "timed out",
    )
    if any(ind in mensagem for ind in indicadores_nao_schema):
        return False

    if isinstance(exc, (TypeError, ValueError, NotImplementedError, ValidationError)):
        return True
    if status_code == 400:
        return True

    nome_classe = type(exc).__name__.lower()
    if "badrequest" in nome_classe or "unprocessable" in nome_classe:
        return True

    indicadores_schema = (
        "json_schema",
        "response_format",
        "additionalproperties",
        "json_validate_failed",
        "tool_use_failed",
        "structured",
        "schema",
        "failed_generation",
    )
    return any(ind in mensagem for ind in indicadores_schema)


def _invocar_estruturado[TModel: BaseModel](
    llm: Any,
    schema: type[TModel],
    mensagens: list[tuple[str, str]],
) -> TModel:
    """Executa `.with_structured_output` com fallback resiliente em runtime."""
    estrategias: tuple[dict[str, Any], ...] = (
        {"method": "json_schema"},
        {"method": "function_calling"},
        {},
    )
    ultimo_erro: Exception | None = None

    for indice, kwargs_metodo in enumerate(estrategias):
        try:
            runnable = llm.with_structured_output(schema, **kwargs_metodo)
        except TypeError as exc:
            ultimo_erro = exc
            continue

        try:
            bruto = runnable.invoke(mensagens)
        except Exception as exc:
            if not _erro_rejeicao_schema_estruturado(exc) or indice == len(estrategias) - 1:
                raise
            _LOGGER.warning(
                "Fallback em with_structured_output(%s) apos falha com %s: %s",
                schema.__name__,
                kwargs_metodo or "padrao",
                type(exc).__name__,
            )
            ultimo_erro = exc
            continue

        if isinstance(bruto, schema):
            return bruto
        return schema.model_validate(bruto)

    assert ultimo_erro is not None
    raise ultimo_erro


def _calcular_confianca_extracao(
    extraido: AtestadoExtraido,
    confianca_ocr: float | None,
) -> float:
    if extraido.legibilidade == "ilegivel":
        if confianca_ocr is not None:
            return round(max(0.0, min(1.0, float(confianca_ocr))), 4)
        return 0.0

    if extraido.confianca_campos:
        valores = [
            max(0.0, min(1.0, float(v)))
            for v in extraido.confianca_campos.values()
            if isinstance(v, (int, float))
        ]
        if valores:
            return round(sum(valores) / len(valores), 4)

    if confianca_ocr is not None:
        return round(max(0.0, min(1.0, float(confianca_ocr))), 4)
    return _CONFIANCA_PADRAO_EXTRATOR


def _tem_campos_essenciais(extraido: AtestadoExtraido) -> bool:
    return any(
        (
            extraido.periodo.inicio is not None,
            extraido.periodo.fim is not None,
            extraido.profissional.numero is not None,
        )
    )


def _normalizar_ascii(texto: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(ch)).lower()


def _validar_grounding_contra_ocr(
    extraido: AtestadoExtraido,
    texto_ocr: str,
) -> AtestadoExtraido:
    """Anula campos estruturados alucinados sem lastro no texto OCR bruto."""
    if extraido.legibilidade != "ok" or not texto_ocr.strip():
        return extraido

    confianca_atualizada = dict(extraido.confianca_campos or {})
    prof = extraido.profissional
    periodo = extraido.periodo
    cid = extraido.cid
    alterou = False

    digitos_ocr = re.sub(r"\D+", "", texto_ocr)
    if prof.numero:
        num_dig = re.sub(r"\D+", "", prof.numero)
        if num_dig and num_dig not in digitos_ocr:
            prof = prof.model_copy(update={"numero": None})
            confianca_atualizada["profissional.numero"] = 0.0
            alterou = True

    if cid:
        cid_norm = re.sub(r"[^A-Z0-9]", "", cid.upper())
        ocr_alfa = re.sub(r"[^A-Z0-9]", "", texto_ocr.upper())
        if cid_norm and cid_norm not in ocr_alfa:
            cid = None
            confianca_atualizada["cid"] = 0.0
            alterou = True

    if periodo.inicio is not None:
        ini = periodo.inicio
        ocr_ascii = _normalizar_ascii(texto_ocr)
        meses_lista = [
            "",
            "janeiro",
            "fevereiro",
            "marco",
            "abril",
            "maio",
            "junho",
            "julho",
            "agosto",
            "setembro",
            "outubro",
            "novembro",
            "dezembro",
        ]
        candidatos_data = (
            f"{ini.day:02d}/{ini.month:02d}",
            f"{ini.day}/{ini.month:02d}",
            f"{ini.day:02d}-{ini.month:02d}",
            f"{ini.year}-{ini.month:02d}-{ini.day:02d}",
            f"{ini.day} de {meses_lista[ini.month]}",
            f"{ini.day:02d} de {meses_lista[ini.month]}",
        )
        anos_ocr = re.findall(r"\b(?:19|20)\d{2}\b", ocr_ascii)
        ano_curto = f"{ini.year % 100:02d}"
        ano_compativel = (
            not anos_ocr
            or str(ini.year) in anos_ocr
            or bool(re.search(rf"/{ano_curto}\b|-{ano_curto}\b", ocr_ascii))
        )
        if not ano_compativel or not any(c in ocr_ascii for c in candidatos_data):
            periodo = PeriodoAfastamento(inicio=None, fim=None)
            confianca_atualizada["periodo.inicio"] = 0.0
            confianca_atualizada["periodo.fim"] = 0.0
            alterou = True

    if not alterou:
        return extraido

    return extraido.model_copy(
        update={
            "profissional": prof,
            "periodo": periodo,
            "cid": cid,
            "confianca_campos": confianca_atualizada,
        }
    )


def extrair_atestado_via_llm(
    entrada_ocr: str | ResultadoOCR,
    *,
    llm: Any | None = None,
    config: A1Config | None = None,
    extrair_cid: bool | None = None,
    limiar_confianca: float | None = None,
    confianca_media_ocr: float | None = None,
    mime: str | None = None,
) -> tuple[AtestadoExtraido, DecisaoAgente]:
    """Extrai `AtestadoExtraido` a partir do texto ou `ResultadoOCR` usando LLM.

    Aplica curto-circuito para OCR vazio/ilegível (sem gastar chamada ao LLM),
    a Política de CID (`POLITICA_EXTRAIR_CID`) e o limiar de confiança `0.8`
    (Anexo E.2), retornando também o bloco de auditoria `DecisaoAgente`.
    """
    cfg = config or obter_config_a1()
    usar_cid = cfg.politica_extrair_cid if extrair_cid is None else extrair_cid
    limiar = cfg.limiar_confianca_campo if limiar_confianca is None else limiar_confianca

    if isinstance(entrada_ocr, ResultadoOCR):
        texto_ocr = entrada_ocr.texto_extraido
        conf_ocr = confianca_media_ocr if confianca_media_ocr is not None else entrada_ocr.confianca_media
        mime_final = mime or entrada_ocr.mime
        ocr_ilegivel = entrada_ocr.legibilidade == "ilegivel"
    else:
        texto_ocr = entrada_ocr
        conf_ocr = confianca_media_ocr
        mime_final = mime
        ocr_ilegivel = False

    if ocr_ilegivel or not texto_ocr.strip() or (conf_ocr is not None and conf_ocr < _LIMIAR_OCR_ILEGIVEL):
        atestado_vazio = AtestadoExtraido(legibilidade="ilegivel")
        conf_decisao = round(max(0.0, min(1.0, float(conf_ocr))), 4) if conf_ocr is not None else 0.0
        return atestado_vazio, DecisaoAgente(
            motivo="documento ilegivel ou vazio no OCR",
            usou_llm=False,
            confianca=conf_decisao,
            modelo=None,
        )

    mensagens = construir_mensagens_extracao(
        texto_ocr,
        extrair_cid=usar_cid,
        limiar_confianca=limiar,
        confianca_media_ocr=conf_ocr,
        mime=mime_final,
    )
    extraido_bruto, modelo_usado, motivo_fb = _invocar_com_cascata(
        AtestadoExtraido, mensagens, llm=llm, cfg=cfg
    )
    extraido = extraido_bruto.aplicar_politica_e_limiar(
        extrair_cid=usar_cid,
        limiar_confianca=limiar,
    )
    extraido = _validar_grounding_contra_ocr(extraido, texto_ocr)

    if extraido.legibilidade == "ok" and not _tem_campos_essenciais(extraido):
        extraido = extraido.model_copy(update={"legibilidade": "ilegivel"})

    motivo = (
        "documento ilegivel apos aplicacao do limiar de confianca"
        if extraido.legibilidade == "ilegivel"
        else "atestado extraido pelo LLM com saida estruturada"
    )
    if motivo_fb:
        motivo += f" (fallback apos {motivo_fb})"
    decisao = DecisaoAgente(
        motivo=motivo,
        usou_llm=True,
        confianca=_calcular_confianca_extracao(extraido, conf_ocr),
        modelo=modelo_usado,
    )
    return extraido, decisao


def analisar_conversa_atestado(
    texto: str,
    historico_resumo: str | None = None,
    registro_inicial: RegistroInicialCaso | None = None,
    *,
    llm: Any | None = None,
    config: A1Config | None = None,
) -> tuple[AnaliseConversaA1, DecisaoAgente]:
    """Analisa uma mensagem do colaborador na ação ``a1.conversar``."""
    cfg = config or obter_config_a1()
    mensagens = construir_mensagens_conversar(
        texto,
        historico_resumo=historico_resumo,
        registro_inicial=registro_inicial,
    )
    analise, modelo_usado, motivo_fb = _invocar_com_cascata(AnaliseConversaA1, mensagens, llm=llm, cfg=cfg)

    faltando = list(dict.fromkeys(analise.faltando))
    precisa_arquivo = registro_inicial is None or not registro_inicial.tem_documento
    if precisa_arquivo and "arquivo" not in faltando:
        faltando.insert(0, "arquivo")

    atualizacoes: dict[str, Any] = {}
    texto_limpo = _limpar_think(analise.texto_resposta)
    if texto_limpo != analise.texto_resposta:
        atualizacoes["texto_resposta"] = texto_limpo
    if faltando != analise.faltando:
        atualizacoes["faltando"] = faltando
    base_texto = atualizacoes.get("texto_resposta", analise.texto_resposta)
    if analise.solicitou_alteracao_contato and "rh" not in base_texto.lower():
        atualizacoes["texto_resposta"] = (
            f"{base_texto.rstrip()} Vou encaminhar sua solicitação de atualização de contato ao RH."
        ).strip()

    if atualizacoes:
        analise = analise.model_copy(update=atualizacoes)

    motivo_final = _limpar_think(analise.motivo)
    if motivo_fb:
        motivo_final = f"{motivo_final} (fallback apos {motivo_fb})".strip()
    decisao = DecisaoAgente(
        motivo=motivo_final,
        usou_llm=True,
        confianca=round(max(0.0, min(1.0, float(analise.confianca))), 4),
        modelo=modelo_usado,
    )
    return analise, decisao
