from politicas.base import PoliticaAlocacao


class INode:
    def __init__(self, identificador, arquivo, blocos):
        self.id = identificador
        self.arquivo = arquivo
        self.blocos = list(blocos)


class PoliticaINode(PoliticaAlocacao):
    def __init__(self, disco):
        super().__init__(disco)
        self.inodes = {}
        self.proximo_inode = 1

    def obter_blocos(self, nome):
        return self.inodes[self.diretorio[nome]].blocos.copy()

    def metadados(self, nome):
        return self.inodes[self.diretorio[nome]].arquivo

    def vincular(self, nome, arquivo, blocos):
        if nome in self.diretorio:
            self.inodes[self.diretorio[nome]].blocos = list(blocos)
            return
        identificador = self.proximo_inode
        self.proximo_inode += 1
        self.inodes[identificador] = INode(identificador, arquivo, blocos)
        self.diretorio[nome] = identificador

    def desvincular(self, nome):
        del self.inodes[self.diretorio.pop(nome)]
