"""Interface HTTP local do simulador. Os dados de cada sessão vivem apenas em RAM."""
import json
import secrets
import threading
import webbrowser
from collections import deque
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import monotonic
from urllib.parse import parse_qs, urlsplit

from comados.terminal import Terminal, novo_sistema, USOS
from experimentos import medir_painel, resultados
from politicas.fat import FAT


class Sessao:
    def __init__(self, politica="inode", blocos=32, tamanho=8, demo=True):
        self.terminal = Terminal(novo_sistema(politica, blocos, tamanho))
        self.historico = deque(maxlen=60)
        self.revisao = 0
        self.acesso = monotonic()
        self.liberados = 0
        self.mensagem = "Selecione um arquivo para ver a relação entre ele e seus blocos."
        s = self.terminal.sistema
        s.usuario = "aluno"
        if demo:
            s.mkdir("aulas")
            s.cd("aulas")
            s.criar("notas.txt", "ABCDEFGHIJKLMNOP")
            self.historico.extend([("pwd", s.atual), ("mapa", "32 blocos · 2 ocupados · 30 livres")])

    def executar(self, linha):
        if self.terminal.sair:
            raise ValueError("Sessão encerrada. Inicie um novo disco ou reinicie a demonstração.")
        if not isinstance(linha, str) or not linha.strip() or len(linha) > 32768:
            raise ValueError("Informe um comando de até 32.768 caracteres.")
        disco = self.terminal.sistema.politica.disco
        antes = {b.indice for b in disco.blocos if b.estado == "ocupado"}
        saida = self.terminal.executar(linha)
        disco = self.terminal.sistema.politica.disco
        depois = {b.indice for b in disco.blocos if b.estado == "ocupado"}
        self.liberados = len(antes - depois)
        self.mensagem = saida if len(saida) < 180 and "\n" not in saida else "Resultado disponível no terminal."
        self.historico.append((linha, saida[:32768]))
        self.revisao += 1
        return saida

    def estado(self):
        t = self.terminal
        s = t.sistema
        p = s.politica
        d = p.disco
        fat = isinstance(p, FAT)
        proprietarios = {}
        arquivos = []
        for nome in s.listar():
            if nome.endswith("/"):
                arquivos.append({"nome": nome[:-1], "pasta": True})
                continue
            caminho = s.caminho(nome)
            meta = p.metadados(caminho)
            arquivos.append(dict(nome=nome, caminho=caminho, bytes=meta.tamanho, dono=meta.dono,
                                 leitura=meta.leitura, escrita=meta.escrita, blocos=p.obter_blocos(caminho),
                                 inode=None if fat else p.diretorio[caminho]))
        for caminho in p.diretorio:
            for i in p.obter_blocos(caminho):
                proprietarios[i] = caminho
        return dict(revisao=self.revisao, caminho=s.atual, usuario=s.usuario, politica="FAT" if fat else "i-node",
                    ssd=d.ssd, largura=d.tamanho_bloco, arquivos=arquivos, lixeira=s.lixeira(),
                    blocos=[[b.estado, proprietarios.get(b.indice)] for b in d.blocos],
                    totais=[d.leituras, d.escritas, d.trims], ultima=t.ultima, liberados=self.liberados,
                    mensagem=self.mensagem, historico=list(self.historico), encerrada=t.sair)


RAIZ = Path(__file__).with_name("web")

ARQUIVOS = {
    "index.html": "text/html",
    "experimentos.html": "text/html",
    "app.js": "text/javascript",
    "tema.js": "text/javascript",
    "estilo.css": "text/css",
    "marca.png": "image/png",
}

ARQUIVOS["experimentos.html"] = "text/html"
ARQUIVOS["guia.css"] = "text/css"
ARQUIVOS["guia.js"] = "text/javascript"

class Servidor(ThreadingHTTPServer):
    def __init__(self, endereco):
        super().__init__(endereco, Requisicao)
        self.sessoes = {}
        self.lock = threading.Lock()


class Requisicao(BaseHTTPRequestHandler):
    def responder(self, corpo, tipo="application/json", status=200, cookie=None):
        if tipo == "application/json":
            corpo = json.dumps(corpo, ensure_ascii=True).encode()
        self.send_response(status)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if cookie:
            self.send_header("Set-Cookie", f"disco={cookie}; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()
        self.wfile.write(corpo)

    def chave(self):
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        return cookies["disco"].value if "disco" in cookies else None

    def do_GET(self):
        caminho = urlsplit(self.path).path
        if caminho == "/api/estado":
            with self.server.lock:
                sessoes = self.server.sessoes
                for k in [k for k, s in sessoes.items() if monotonic() - s.acesso > 14400]:
                    del sessoes[k]
                chave = self.chave()
                if chave not in sessoes:
                    chave = secrets.token_urlsafe(24)
                    sessoes[chave] = Sessao()
                sessao = sessoes[chave]
                sessao.acesso = monotonic()
                estado = sessao.estado()
            return self.responder(estado, cookie=chave)
        if caminho == "/api/guia":
            return self.responder({cmd: uso for cmd, (uso, _, _) in USOS.items()})
                
        if caminho == "/api/experimentos/medir":
            params = parse_qs(urlsplit(self.path).query)

            try:
                dados = medir_painel(
                    int(params.get("blocos", ["32"])[0]),
                    int(params.get("ocupacao", ["50"])[0]),
                    params.get("midia", ["HDD"])[0],
                    int(params.get("repeticoes", ["100"])[0]),
                )
            except ValueError as erro:
                return self.responder({"erro": str(erro)}, status=400)

            return self.responder(dados)
        if caminho == "/api/experimentos":
            return self.responder({"texto": resultados()})
        nome = "index.html" if caminho == "/" else caminho[1:]
        if nome not in ARQUIVOS:
            return self.responder({"erro": "Recurso inexistente."}, status=404)
        self.responder((RAIZ / nome).read_bytes(), ARQUIVOS[nome])

    def do_POST(self):
        if self.path not in ("/api/comando", "/api/disco", "/api/demo"):
            return self.responder({"erro": "Recurso inexistente."}, status=404)
        porta = self.server.server_port
        origens = {f"http://127.0.0.1:{porta}", f"http://localhost:{porta}"}
        if self.headers.get("Origin") not in origens or self.headers.get_content_type() != "application/json":
            return self.responder({"erro": "Origem ou formato inválido."}, status=403)
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
            if not 0 < tamanho <= 256000:
                raise ValueError("Tamanho de solicitação inválido.")
            dados = json.loads(self.rfile.read(tamanho))
            if not isinstance(dados, dict):
                raise ValueError("Objeto JSON esperado.")
            with self.server.lock:
                chave = self.chave()
                sessao = self.server.sessoes.get(chave)
                if not sessao or sessao.revisao != dados.get("revisao"):
                    return self.responder({"erro": "A sessão mudou. Confira o estado e repita a ação."}, status=409)
                sessao.acesso = monotonic()
                saida = ""
                if self.path == "/api/comando":
                    saida = sessao.executar(dados.get("linha"))
                else:
                    politica = dados.get("politica", "inode")
                    n, b = dados.get("blocos", 32), dados.get("tamanho", 8)
                    if politica not in ("fat", "inode") or type(n) is not int or type(b) is not int:
                        raise ValueError("Configuração inválida.")
                    if not 1 <= n <= 4096 or not 1 <= b <= 65536:
                        raise ValueError("Use 1–4096 blocos e 1–65536 bytes por bloco.")
                    nova = Sessao() if self.path == "/api/demo" else Sessao(politica, n, b, False)
                    nova.revisao = sessao.revisao + 1
                    self.server.sessoes[chave] = sessao = nova
                resposta = {"estado": sessao.estado(), "saida": saida, "ok": sessao.terminal.ok}
            self.responder(resposta)
        except (ValueError, UnicodeError) as erro:
            self.responder({"erro": str(erro)}, status=400)


def iniciar(porta=8000, abrir=True):
    try:
        servidor = Servidor(("127.0.0.1", porta))
    except OSError as erro:
        raise SystemExit(f"Falha ao abrir a porta {porta}: {erro}. Tente --porta 8001.")
    url = f"http://127.0.0.1:{servidor.server_port}"
    print(f"Simulador: {url}\nEncerre com Ctrl+C.", flush=True)
    if abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()