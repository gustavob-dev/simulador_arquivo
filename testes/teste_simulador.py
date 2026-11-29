import unittest

from comados.terminal import Terminal, novo_sistema
from experimentos import medir_retorno


class CasosDoDisco:
    def setUp(self):
        self.s = novo_sistema(self.politica, 6, 4)
        self.d = self.s.politica.disco

    def test_recuperacao_e_blocos_fragmentados(self):
        for nome in "abc":
            self.s.criar(nome, nome)
        self.s.apagar("b")
        self.s.criar("longo", "12345678")
        self.assertEqual(self.s.politica.obter_blocos("/longo"), [1, 3])
        antes = self.d.escritas
        self.s.apagar("longo")
        self.assertEqual(self.d.escritas, antes)
        self.s.recuperar("longo")
        self.assertEqual(self.s.ler("longo"), "12345678")
        self.assertEqual(self.s.ler("c"), "c")

    def test_reutilizacao_seguida_de_exclusao(self):
        self.s.criar("velho", "original")
        self.s.apagar("velho")
        self.s.criar("novo", "xy")
        self.s.apagar("novo")
        with self.assertRaisesRegex(ValueError, "reutilizados"):
            self.s.recuperar("velho")
        self.assertEqual(self.s.lixeira(), ["novo"])
        self.s.recuperar("novo")
        self.assertEqual(self.s.ler("novo"), "xy")

    def test_seguro_e_trim(self):
        self.s.criar("a", "12345")
        antes = self.d.escritas
        self.s.apagar_seguro("a")
        self.assertEqual(self.d.escritas - antes, 2)
        self.assertEqual(self.d.blocos[1].conteudo, bytes(4))
        self.d.ssd = True
        self.s.criar("b", "12345")
        antes = self.d.escritas
        self.s.apagar("b")
        self.assertEqual(self.d.escritas, antes)
        self.assertEqual(self.d.trims, 2)
        for nome in ("a", "b"):
            with self.assertRaises(ValueError):
                self.s.recuperar(nome)

    def test_sem_espaco_e_nome_em_uso(self):
        self.s.criar("a", "antigo")
        self.s.apagar("a")
        self.s.criar("a", "")
        with self.assertRaises(ValueError):
            self.s.recuperar("a")
        self.assertEqual(self.s.ler("a"), "")
        antes = self.d.escritas
        with self.assertRaisesRegex(ValueError, "insuficiente"):
            self.s.escrever("a", "x" * 25)
        self.assertEqual(self.s.ler("a"), "")
        self.assertEqual(self.d.escritas, antes)

    def test_diretorios_e_donos(self):
        self.s.mkdir("a")
        self.s.criar("dados", "raiz")
        self.s.cd("a")
        self.s.criar("dados", "local")
        self.s.permissao("dados", "ana", "r-")
        self.assertEqual(self.s.ler("../dados"), "raiz")
        with self.assertRaises(ValueError):
            self.s.escrever("dados", "x")
        with self.assertRaises(ValueError):
            self.s.permissao("dados", "usuario", "rw")
        self.s.usuario = "ana"
        self.s.permissao("dados", "ana", "-w")
        with self.assertRaises(ValueError):
            self.s.ler("dados")
        self.s.apagar("dados")
        self.s.usuario = "outro"
        self.assertEqual(self.s.lixeira(), [])
        with self.assertRaises(ValueError):
            self.s.recuperar("dados")

    def test_utf8_cursor_e_edicao_parcial(self):
        self.s.criar("a", "abcáxyz")
        self.assertEqual(self.s.politica.metadados("/a").tamanho, 8)
        self.assertEqual(self.s.ler_seq("a", 3), "abc")
        self.assertEqual(self.s.ler_seq("a", 2), "á")
        with self.assertRaises(ValueError):
            self.s.escrever("a", "Q", 3)
        self.s.escrever("a", "AB", 3)
        self.s.escrever("a", "12")
        self.assertEqual(self.s.ler("a"), "abcAB12z")
        self.s.posicionar("a", 8)
        self.s.escrever("a", "!")
        self.assertEqual(self.s.ler("a", 7), "z!")

    def test_reiniciar_reverte_a_escrita(self):
        self.s.criar("a", "Sistemas")
        t = Terminal(self.s)
        self.assertIn("Queda", t.executar("queda a 123456789"))
        self.assertIn("reiniciar", t.executar("ler a"))
        t.executar("reiniciar")
        self.assertEqual(t.executar("ler a"), "Sistemas")
        self.assertEqual(len(self.s.politica.obter_blocos("/a")), 2)

    def test_terminal_e_argumentos(self):
        t = Terminal(self.s)
        t.executar('criar "meu arquivo" "dois  espaços"')
        self.assertEqual(t.executar('ler "meu arquivo"'), "dois  espaços")
        for linha in ("apagar", "ler a xx", "modo fita", 'criar "aberto'):
            self.assertTrue(t.executar(linha).startswith("Erro:"))
        t.executar('apagar_seguro "meu arquivo"')
        self.assertIn("4 escritas", t.executar("estatisticas"))

    def test_arquivo_vazio_com_disco_cheio(self):
        self.s.criar("cheio", "x" * 24)
        self.s.criar("vazio", "")
        self.s.apagar("vazio")
        self.s.recuperar("vazio")
        self.assertEqual(self.s.ler("vazio"), "")
        self.assertEqual(self.s.politica.obter_blocos("/vazio"), [])

    def test_experimento_com_e_sem_trim(self):
        self.assertEqual(medir_retorno(self.politica, 8, 1, 0, False, 4), 1)
        self.assertEqual(medir_retorno(self.politica, 8, 1, 1, False, 4), 0)
        self.assertEqual(medir_retorno(self.politica, 8, 1, 0, True, 4), 0)


class TesteFAT(CasosDoDisco, unittest.TestCase):
    politica = "fat"


class TesteINode(CasosDoDisco, unittest.TestCase):
    politica = "inode"


if __name__ == "__main__":
    unittest.main()
