import posixpath
from copy import deepcopy


class SistemaDeArquivos:
    def __init__(self, politica):
        self.politica = politica
        self.pastas = {"/"}
        self.atual = "/"
        self.usuario = "usuario"
        self.cursores = {}
        self.journal = None

    def caminho(self, nome):
        if not nome or "\0" in nome:
            raise ValueError("Nome inválido.")
        partes = nome.split("/")
        atual = "/" if nome.startswith("/") else self.atual
        for parte in partes:
            if atual not in self.pastas:
                raise ValueError("Um componente do caminho não é um diretório.")
            if parte == "..":
                atual = posixpath.dirname(atual) or "/"
            elif parte not in ("", "."):
                atual = posixpath.join(atual, parte)
        return atual

    def livre(self, nome):
        alvo = self.caminho(nome)
        if alvo in self.pastas or alvo in self.politica.diretorio:
            raise ValueError("Já existe uma entrada com esse nome.")
        return alvo

    def arquivo(self, nome, acesso=None):
        alvo = self.caminho(nome)
        if alvo not in self.politica.diretorio:
            raise ValueError("Arquivo não encontrado.")
        meta = self.politica.metadados(alvo)
        if acesso and not getattr(meta, acesso):
            raise ValueError("Permissão de " + acesso + " negada.")
        return alvo

    def criar(self, nome, conteudo):
        alvo = self.livre(nome)
        self.politica.criar(alvo, conteudo, self.usuario)
        return "Arquivo criado."

    def mkdir(self, nome):
        self.pastas.add(self.livre(nome))
        return "Diretório criado."

    def cd(self, nome):
        alvo = self.caminho(nome)
        if alvo not in self.pastas:
            raise ValueError("Diretório não encontrado.")
        self.atual = alvo
        return alvo

    def listar(self):
        entradas = [posixpath.basename(p) + "/" for p in self.pastas
                    if p != "/" and posixpath.dirname(p) == self.atual]
        entradas.extend(posixpath.basename(p) for p in self.politica.listar()
                        if posixpath.dirname(p) == self.atual)
        return sorted(entradas)

    def ler(self, nome, posicao=0, quantidade=None):
        return self.politica.ler(self.arquivo(nome, "leitura"), posicao, quantidade)

    def ler_seq(self, nome, quantidade):
        alvo = self.arquivo(nome, "leitura")
        chave = (self.usuario, alvo)
        pos = self.cursores.get(chave, 0)
        texto = self.politica.ler(alvo, pos, quantidade)
        self.cursores[chave] = pos + len(texto.encode("utf-8"))
        return texto

    def posicionar(self, nome, pos):
        alvo = self.arquivo(nome)
        self.politica.validar_limite(alvo, pos)
        self.cursores[self.usuario, alvo] = pos
        return f"Cursor no byte {pos}."

    def escrever(self, nome, texto, posicao=None):
        alvo = self.arquivo(nome, "escrita")
        chave = (self.usuario, alvo)
        pos = self.cursores.get(chave, 0) if posicao is None else posicao
        self.politica.escrever(alvo, pos, texto)
        if posicao is None:
            self.cursores[chave] = pos + len(texto.encode("utf-8"))
        return "Gravação concluída."

    def apagar(self, nome, seguro=False):
        alvo = self.arquivo(nome, "escrita")
        self.politica.apagar(alvo, seguro)
        self.cursores = {k: v for k, v in self.cursores.items() if k[1] != alvo}
        if seguro:
            return "Blocos sobrescritos com zeros e liberados."
        if self.politica.disco.ssd:
            return "Arquivo apagado. O TRIM zerou os blocos liberados."
        return "Arquivo apagado. Os blocos foram liberados."

    def apagar_seguro(self, nome):
        return self.apagar(nome, True)

    def lixeira(self):
        return sorted(posixpath.basename(p) for p, r in self.politica.apagados.items()
                      if posixpath.dirname(p) == self.atual and r.arquivo.dono == self.usuario
                      and self.politica.intacto(r) and p not in self.politica.diretorio
                      and p not in self.pastas)

    def recuperar(self, nome):
        alvo = self.caminho(nome)
        if alvo in self.pastas:
            raise ValueError("Há um diretório nesse caminho.")
        registro = self.politica.apagados.get(alvo)
        if registro and registro.arquivo.dono != self.usuario:
            raise ValueError("Somente o dono pode recuperar o arquivo.")
        self.politica.recuperar(alvo)
        return "Arquivo recuperado."

    def permissao(self, nome, dono, modo):
        meta = self.politica.metadados(self.arquivo(nome))
        if self.usuario != meta.dono:
            raise ValueError("Somente o dono pode alterar as permissões.")
        if not dono or modo not in ("rw", "r-", "-w", "--"):
            raise ValueError("Informe o dono e um modo: rw, r-, -w ou --.")
        meta.dono = dono
        meta.leitura = "r" in modo
        meta.escrita = "w" in modo
        return "Permissões atualizadas."

    def detalhes(self, nome):
        alvo = self.arquivo(nome)
        p = self.politica
        meta = p.metadados(alvo)
        modo = ("r" if meta.leitura else "-") + ("w" if meta.escrita else "-")
        blocos = p.obter_blocos(alvo)
        if hasattr(p, "tabela_fat"):
            estrutura = "FAT: " + " → ".join(map(str, [*blocos, "FIM"]))
        else:
            estrutura = f"i-node {p.diretorio[alvo]} → {blocos}"
        return f"{alvo} · {meta.tamanho} bytes · {meta.dono} · {modo}\n{estrutura}"

    def mapa(self):
        return self.politica.disco.mapa()

    def simular_queda(self, nome, texto):
        # Imagem anterior em RAM para o experimento de undo de uma única escrita.
        alvo = self.arquivo(nome, "escrita")
        if not texto:
            raise ValueError("Informe texto para gravar.")
        anterior = deepcopy(self.politica)

        class QuedaSimulada(Exception):
            pass

        def interromper():
            raise QuedaSimulada

        try:
            self.politica.escrever(alvo, 0, texto, interromper)
        except QuedaSimulada:
            self.journal = anterior
            return "Queda após gravar o primeiro bloco. Execute reiniciar."

    def reiniciar(self):
        if self.journal is None:
            return "Disco consistente."
        disco = self.politica.disco
        restaurado = self.journal.disco
        restaurado.leituras, restaurado.escritas, restaurado.trims = disco.leituras, disco.escritas, disco.trims
        self.politica = self.journal
        self.journal = None
        return "Transação desfeita. Conteúdo anterior restaurado."
