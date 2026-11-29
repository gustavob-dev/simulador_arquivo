import shlex
from time import perf_counter

from disco import DiscoVirtual
from politicas.fat import FAT
from politicas.inode import PoliticaINode
from sistema_arquivos import SistemaDeArquivos


def novo_sistema(politica="fat", blocos=32, tamanho=8):
    classes = {"fat": FAT, "inode": PoliticaINode}
    return SistemaDeArquivos(classes[politica](DiscoVirtual(blocos, tamanho)))


# Sintaxe, menor número de argumentos, maior número (None aceita texto livre).
USOS = {
    "criar": ("nome texto", 2, None), "ls": ("", 0, 0),
    "ler": ("nome [posição [bytes]]", 1, 3),
    "ler_seq": ("nome bytes", 2, 2), "posicionar": ("nome posição", 2, 2),
    "escrever": ("nome texto", 2, None), "escrever_em": ("nome posição texto", 3, None),
    "mkdir": ("pasta", 1, 1), "cd": ("pasta", 1, 1), "pwd": ("", 0, 0),
    "apagar": ("nome", 1, 1), "apagar_seguro": ("nome", 1, 1),
    "recuperar": ("nome", 1, 1), "lixeira": ("", 0, 0), "mapa": ("", 0, 0),
    "info": ("nome", 1, 1), "permissao": ("nome dono rw|r-|-w|--", 3, 3),
    "usuario": ("nome", 1, 1), "modo": ("hdd|ssd", 1, 1),
    "estatisticas": ("", 0, 0), "queda": ("nome texto", 2, None),
    "reiniciar": ("", 0, 0), "ajuda": ("", 0, 0), "sair": ("", 0, 0),
}


def ajuda():
    return "\n".join(f"{cmd} {uso}".rstrip() for cmd, (uso, _, _) in USOS.items()) + (
        '\n\nExemplo: criar aula "olá mundo"\n'
        'Use aspas em nomes com espaços. Posições e comprimentos são em bytes UTF-8.'
        '\nler lê o arquivo inteiro por padrão. ler_seq e escrever usam o cursor.'
        '\nescrever_em sobrescreve a partir da posição indicada. info mostra os blocos.'
        '\nO dono define r (ler) e w (escrever/apagar) para os usuários da simulação.'
    )


class Terminal:
    def __init__(self, sistema):
        self.sistema = sistema
        self.sair = False
        self.ultima = None
        self.ok = True

    def executar(self, linha):
        s = self.sistema
        d = s.politica.disco
        leituras, escritas, trims = d.leituras, d.escritas, d.trims
        inicio = perf_counter()
        self.ok = True
        cmd = ""
        try:
            partes = shlex.split(linha)
            if not partes:
                return ""
            cmd, *args = partes
            if cmd not in USOS:
                raise ValueError("Comando desconhecido. Digite ajuda.")
            uso, minimo, maximo = USOS[cmd]
            if len(args) < minimo or (maximo is not None and len(args) > maximo):
                raise ValueError(f"Uso: {cmd} {uso}")
            if s.journal is not None and cmd not in ("reiniciar", "ajuda", "sair"):
                raise ValueError("Gravação interrompida. Execute reiniciar.")
            return self._comando(cmd, args)
        except ValueError as erro:
            self.ok = False
            return f"Erro: {erro}"
        finally:
            if cmd and cmd != "estatisticas":
                self.ultima = (cmd, d.leituras - leituras, d.escritas - escritas,
                               d.trims - trims, (perf_counter() - inicio) * 1000)

    def _comando(self, cmd, a):
        s = self.sistema
        d = s.politica.disco
        if cmd == "ajuda":
            return ajuda()
        if cmd == "sair":
            self.sair = True
            return "Simulação encerrada."
        if cmd == "criar":
            return s.criar(a[0], " ".join(a[1:]))
        if cmd == "ls":
            return "\n".join(s.listar()) or "Diretório vazio."
        if cmd == "ler":
            return s.ler(a[0], *map(int, a[1:]))
        if cmd == "ler_seq":
            return s.ler_seq(a[0], int(a[1]))
        if cmd == "posicionar":
            return s.posicionar(a[0], int(a[1]))
        if cmd == "escrever":
            return s.escrever(a[0], " ".join(a[1:]))
        if cmd == "escrever_em":
            return s.escrever(a[0], " ".join(a[2:]), int(a[1]))
        if cmd == "pwd":
            return s.atual
        if cmd == "info":
            return s.detalhes(a[0])
        if cmd == "lixeira":
            return "\n".join(s.lixeira()) or "Sem candidatos neste diretório."
        if cmd == "permissao":
            return s.permissao(*a)
        if cmd == "usuario":
            if not a[0].strip():
                raise ValueError("Informe um nome de usuário.")
            s.usuario = a[0]
            return "Usuário ativo: " + s.usuario
        if cmd == "modo":
            if a[0].lower() not in ("hdd", "ssd"):
                raise ValueError("Use modo hdd ou modo ssd.")
            d.ssd = a[0].lower() == "ssd"
            return "Modo " + a[0].upper() + " ativo nas próximas exclusões."
        if cmd == "queda":
            return s.simular_queda(a[0], " ".join(a[1:]))
        if cmd == "estatisticas":
            resultado = f"Total: {d.leituras} leituras · {d.escritas} escritas · {d.trims} TRIM"
            if self.ultima:
                op, l, e, t, ms = self.ultima
                resultado += f"\n{op}: {l} leituras · {e} escritas · {t} TRIM · {ms:.3f} ms"
            return resultado
        operacoes = {"cd": s.cd, "mkdir": s.mkdir, "apagar": s.apagar,
                     "apagar_seguro": s.apagar_seguro, "recuperar": s.recuperar,
                     "reiniciar": s.reiniciar, "mapa": s.mapa}
        return operacoes[cmd](*a)
