class Bloco:
    def __init__(self, indice):
        self.indice = indice
        self.conteudo = b""
        self.estado = "vazio"
        self.geracao = 0

    def __str__(self):
        return {"ocupado": "#", "residuo": "~", "vazio": "."}[self.estado]


class DiscoVirtual:
    def __init__(self, quantidade_blocos=32, tamanho_bloco=8):
        if min(quantidade_blocos, tamanho_bloco) < 1:
            raise ValueError("As dimensões devem ser positivas.")
        self.quantidade_blocos = quantidade_blocos
        self.tamanho_bloco = tamanho_bloco
        self.blocos = [Bloco(i) for i in range(quantidade_blocos)]
        self.leituras = self.escritas = self.trims = 0
        self.ssd = False

    def encontrar_blocos_livres(self, quantidade):
        livres = [b.indice for b in self.blocos if b.estado != "ocupado"]
        if len(livres) < quantidade:
            return None
        return livres[:quantidade]

    def escrever_bloco(self, indice, conteudo):
        if len(conteudo) > self.tamanho_bloco:
            raise ValueError("Conteúdo maior que um bloco.")
        bloco = self.blocos[indice]
        bloco.conteudo = conteudo
        bloco.estado = "ocupado"
        bloco.geracao += 1
        self.escritas += 1

    def ler_bloco(self, indice):
        self.leituras += 1
        return self.blocos[indice].conteudo

    def liberar_bloco(self, indice):
        bloco = self.blocos[indice]
        if self.ssd:
            bloco.conteudo = bytes(self.tamanho_bloco)
            bloco.estado = "vazio"
            bloco.geracao += 1
            self.trims += 1
        else:
            bloco.estado = "residuo"

    def apagar_bloco_seguro(self, indice):
        self.escrever_bloco(indice, bytes(self.tamanho_bloco))
        self.blocos[indice].estado = "vazio"

    def mapa(self):
        linhas = []
        for inicio in range(0, len(self.blocos), 8):
            linha = self.blocos[inicio:inicio + 8]
            linhas.append("  ".join(f"{b.indice:02} {b}" for b in linha))
        return "\n".join(linhas)

    def mostrar_mapa(self):
        print(self.mapa(), "\n# ocupado   ~ livre com resíduos   . vazio")
