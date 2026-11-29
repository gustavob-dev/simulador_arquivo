from abc import ABC, abstractmethod
from dataclasses import dataclass

from arquivo import Arquivo


@dataclass
class Excluido:
    arquivo: Arquivo
    blocos: list
    geracoes: list


class PoliticaAlocacao(ABC):
    def __init__(self, disco):
        self.disco = disco
        self.diretorio = {}
        self.apagados = {}

    @abstractmethod
    def obter_blocos(self, nome):
        """Devolve os índices na ordem lógica do arquivo."""

    @abstractmethod
    def metadados(self, nome):
        """Localiza o objeto Arquivo."""

    @abstractmethod
    def vincular(self, nome, arquivo, blocos):
        """Registra ou atualiza uma cadeia FAT ou um i-node."""

    @abstractmethod
    def desvincular(self, nome):
        """Remove os metadados ativos e solta os ponteiros."""

    def reservar(self, quantidade):
        blocos = self.disco.encontrar_blocos_livres(quantidade)
        if blocos is None:
            raise ValueError("Espaço insuficiente. O arquivo foi preservado.")
        return blocos

    def criar(self, nome, conteudo, dono="usuario"):
        if nome in self.diretorio:
            raise ValueError("Já existe um arquivo com esse nome.")
        dados = conteudo.encode("utf-8")
        largura = self.disco.tamanho_bloco
        blocos = self.reservar((len(dados) + largura - 1) // largura)
        for i, bloco in enumerate(blocos):
            self.disco.escrever_bloco(bloco, dados[i * largura:(i + 1) * largura])
        self.vincular(nome, Arquivo(nome, len(dados), dono), blocos)

    def ler_bytes(self, nome, inicio, fim):
        if fim <= inicio:
            return b""
        largura = self.disco.tamanho_bloco
        primeiro = inicio // largura
        indices = self.obter_blocos(nome)[primeiro:(fim - 1) // largura + 1]
        dados = b"".join(self.disco.ler_bloco(i) for i in indices)
        deslocamento = inicio % largura
        return dados[deslocamento:deslocamento + fim - inicio]

    def validar_limite(self, nome, posicao):
        tamanho = self.metadados(nome).tamanho
        if not 0 <= posicao <= tamanho:
            raise ValueError("Posição fora do arquivo.")
        if 0 < posicao < tamanho:
            byte = self.ler_bytes(nome, posicao, posicao + 1)[0]
            if byte & 0xc0 == 0x80:
                raise ValueError("A posição divide um caractere UTF-8.")

    def ler(self, nome, inicio=0, quantidade=None):
        tamanho = self.metadados(nome).tamanho
        if quantidade is not None and quantidade < 0:
            raise ValueError("A quantidade deve ser positiva ou zero.")
        fim = tamanho if quantidade is None else min(tamanho, inicio + quantidade)
        self.validar_limite(nome, inicio)
        self.validar_limite(nome, fim)
        return self.ler_bytes(nome, inicio, fim).decode("utf-8")

    def escrever(self, nome, inicio, texto, interromper=None):
        arquivo = self.metadados(nome)
        largura = self.disco.tamanho_bloco
        dados = texto.encode("utf-8")
        fim = inicio + len(dados)
        self.validar_limite(nome, inicio)
        self.validar_limite(nome, min(fim, arquivo.tamanho))
        if not dados:
            return
        blocos = self.obter_blocos(nome)
        total = max(arquivo.tamanho, fim)
        necessarios = (total + largura - 1) // largura
        blocos += self.reservar(necessarios - len(blocos))
        for i in range(inicio // largura, (fim - 1) // largura + 1):
            base = i * largura
            de = max(inicio, base)
            ate = min(fim, base + largura)
            prefixo = sufixo = b""
            if de > base or ate < min(base + largura, arquivo.tamanho):
                anterior = self.disco.ler_bloco(blocos[i])
                prefixo = anterior[:de - base]
                sufixo = anterior[ate - base:]
            self.disco.escrever_bloco(blocos[i], prefixo + dados[de-inicio:ate-inicio] + sufixo)
            if interromper:
                interromper()
        arquivo.tamanho = total
        self.vincular(nome, arquivo, blocos)

    def apagar(self, nome, seguro=False):
        arquivo = self.metadados(nome)
        blocos = self.obter_blocos(nome)
        if seguro or self.disco.ssd:
            self.apagados.pop(nome, None)
        else:
            self.apagados[nome] = Excluido(
                arquivo, blocos, [self.disco.blocos[i].geracao for i in blocos]
            )
        self.desvincular(nome)
        for i in blocos:
            if seguro:
                self.disco.apagar_bloco_seguro(i)
            else:
                self.disco.liberar_bloco(i)

    def apagar_seguro(self, nome):
        self.apagar(nome, seguro=True)

    def intacto(self, registro):
        return all(self.disco.blocos[i].estado == "residuo"
                   and self.disco.blocos[i].geracao == geracao
                   for i, geracao in zip(registro.blocos, registro.geracoes))

    def recuperar(self, nome):
        registro = self.apagados.get(nome)
        if registro is None:
            raise ValueError("Sem registro recuperável para este arquivo.")
        if nome in self.diretorio:
            raise ValueError("Já existe um arquivo com esse nome.")
        if not self.intacto(registro):
            raise ValueError("Falha: blocos já reutilizados.")
        self.vincular(nome, registro.arquivo, registro.blocos)
        for i in registro.blocos:
            self.disco.blocos[i].estado = "ocupado"
        del self.apagados[nome]

    def listar(self):
        return sorted(self.diretorio)
