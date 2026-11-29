from politicas.base import PoliticaAlocacao


class FAT(PoliticaAlocacao):
    FIM = -1

    def __init__(self, disco):
        super().__init__(disco)
        self.tabela_fat = dict.fromkeys(range(disco.quantidade_blocos))

    def obter_blocos(self, nome):
        atual = self.diretorio[nome]["inicio"]
        blocos = []
        while atual != self.FIM:
            blocos.append(atual)
            atual = self.tabela_fat[atual]
        return blocos

    def metadados(self, nome):
        return self.diretorio[nome]["arquivo"]

    def vincular(self, nome, arquivo, blocos):
        for i, bloco in enumerate(blocos):
            self.tabela_fat[bloco] = blocos[i + 1] if i + 1 < len(blocos) else self.FIM
        self.diretorio[nome] = {"inicio": blocos[0] if blocos else self.FIM, "arquivo": arquivo}

    def desvincular(self, nome):
        for bloco in self.obter_blocos(nome):
            self.tabela_fat[bloco] = None
        del self.diretorio[nome]
