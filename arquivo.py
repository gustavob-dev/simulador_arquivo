class Arquivo:
    def __init__(self, nome, tamanho, dono="usuario"):
        self.nome = nome
        self.tamanho = tamanho
        self.dono = dono

        self.leitura = True
        self.escrita = True

    def __str__(self):
        return f"{self.nome} ({self.tamanho} bytes)"
