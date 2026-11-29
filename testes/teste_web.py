"""Verifica o contrato HTTP usado pela primeira tela, sem instalar dependências."""
import json
import threading
import unittest
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request

from servidor_web import Servidor


class Cliente:
    def __init__(self, base):
        self.base = base
        self.http = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
        self.estado = self.get("/api/estado")

    def get(self, caminho):
        with self.http.open(self.base + caminho) as resposta:
            return json.load(resposta)

    def enviar(self, rota, **campos):
        dados = {"revisao": self.estado["revisao"], **campos}
        req = Request(self.base + "/api/" + rota, json.dumps(dados).encode(),
                      {"Content-Type": "application/json", "Origin": self.base})
        with self.http.open(req) as resposta:
            resultado = json.load(resposta)
        self.estado = resultado["estado"]
        return resultado

    def comando(self, linha):
        return self.enviar("comando", linha=linha)


class TesteWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = Servidor(("127.0.0.1", 0))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def setUp(self):
        self.c = Cliente(self.url)

    def test_demo_e_recarga(self):
        s = self.c.estado
        self.assertEqual((s["usuario"], s["caminho"], s["politica"]), ("aluno", "/aulas", "i-node"))
        self.assertEqual(len(s["blocos"]), 32)
        self.assertEqual(s["arquivos"][0]["bytes"], 16)
        self.assertEqual(s["arquivos"][0]["blocos"], [0, 1])
        self.c.comando("criar roteiro ABCDEFGHIJKLMNOP")
        self.assertEqual(self.c.get("/api/estado"), self.c.estado)
        self.assertEqual(len(Cliente(self.url).estado["arquivos"]), 1)

    def test_exclusao_recuperacao_e_metricas(self):
        self.c.comando("apagar notas.txt")
        self.assertEqual(self.c.estado["ultima"][2], 0)
        self.assertEqual(self.c.estado["liberados"], 2)
        self.assertEqual(self.c.estado["lixeira"], ["notas.txt"])
        self.assertEqual(self.c.estado["blocos"][0], ["residuo", None])
        self.c.comando("recuperar notas.txt")
        self.assertEqual(self.c.comando("ler notas.txt")["saida"], "ABCDEFGHIJKLMNOP")

    def test_midia_e_conflito_de_revisao(self):
        versao = self.c.estado["revisao"]
        self.c.comando("modo ssd")
        with self.assertRaises(HTTPError) as e:
            self.c.enviar("comando", revisao=versao, linha="apagar notas.txt")
        self.assertEqual(e.exception.code, 409)
        self.c.comando("apagar notas.txt")
        self.assertEqual(self.c.estado["ultima"][3], 2)
        self.assertFalse(self.c.estado["lixeira"])
        self.assertEqual(self.c.estado["blocos"][1], ["vazio", None])

    def test_trocar_disco_e_restaurar_demo(self):
        self.c.enviar("disco", politica="fat", blocos=75, tamanho=16)
        self.assertEqual(len(self.c.estado["blocos"]), 75)
        self.assertEqual(self.c.estado["caminho"], "/")
        self.assertFalse(self.c.estado["arquivos"])
        self.c.comando("criar a exemplo")
        self.assertIsNone(self.c.estado["arquivos"][0]["inode"])
        self.c.enviar("demo")
        self.assertEqual(self.c.estado["caminho"], "/aulas")

    def test_arquivos_estaticos_e_comandos_entre_camadas(self):
        for recurso in ("/", "/app.js", "/tema.js", "/estilo.css", "/marca.png"):
            with self.c.http.open(self.url + recurso) as r:
                self.assertGreater(len(r.read()), 0)
        self.c.comando("mkdir grupo")
        self.c.comando("cd grupo")
        self.assertTrue(self.c.comando("""criar "arquivo com espaço" "conteúdo real" """)["ok"])
        self.assertEqual(self.c.estado["arquivos"][0]["caminho"], "/aulas/grupo/arquivo com espaço")
        self.assertEqual(self.c.comando('ler "arquivo com espaço"')["saida"], "conteúdo real")
        self.assertIn("recuperar", self.c.get("/api/guia"))
        self.assertIn("RECUPERAÇÃO", self.c.get("/api/experimentos")["texto"])