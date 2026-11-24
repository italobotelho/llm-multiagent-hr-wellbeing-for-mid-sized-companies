"""(provisório na Fase 4; o grafo completo entra na Fase 5)"""


def iniciar():
    pass


def encerrar():
    pass


def retomar_se_esperando(thread_id, id_mensagem, resultado):
    return False


def aplicar_fora_do_grafo(t, resultado):
    from ..casos import processador

    processador.aplicar(t, resultado)


def avisar_expirada(t):
    pass
