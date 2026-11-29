"""Experimentos pareados e reproduzíveis em discos independentes."""
from random import Random
from time import perf_counter

from comados.terminal import novo_sistema


def medir_retorno(politica, capacidade, ocupacao, novos, ssd, repeticoes=24):
    acertos = 0
    for rodada in range(repeticoes):
        sorteio = Random(rodada)
        s = novo_sistema(politica, capacidade, 8)
        s.politica.disco.ssd = ssd
        # Ocupação e posição do alvo variam sem favorecer uma política.
        quantidade = max(1, int(capacidade * ocupacao))
        nomes = [f"a{i}" for i in range(capacidade)]
        for nome in nomes:
            s.criar(nome, nome)
        sorteio.shuffle(nomes)
        for nome in nomes[quantidade:]:
            s.apagar(nome)
        alvo = nomes[0]
        s.apagar(alvo)
        for i in range(novos):
            if s.politica.disco.encontrar_blocos_livres(1) is None:
                break
            s.criar(f"novo{i}", "novo")
        try:
            s.recuperar(alvo)
        except ValueError:
            continue
        acertos += s.ler(alvo) == alvo
    return acertos / repeticoes


def medir_painel(blocos, ocupacao, midia, repeticoes):
    if blocos not in (16, 32, 64) or ocupacao not in (25, 50, 75):
        raise ValueError("Escolha um tamanho e uma ocupação disponíveis.")

    if midia not in ("HDD", "SSD") or not 1 <= repeticoes <= 200:
        raise ValueError("Escolha HDD ou SSD e use de 1 a 200 repetições.")

    politicas = ("fat", "inode")

    # Gráfico de recuperação: calcula todos os pontos antes de medir os custos.
    livres = blocos - blocos * ocupacao // 100 + 1
    limite = min(10, livres)
    pontos = sorted({0, limite, *range(2, limite + 1, 2)})

    curva = []
    for novos in pontos:
        taxas = []
        for politica in politicas:
            taxa = medir_retorno(
                politica, blocos, ocupacao / 100, novos,
                midia == "SSD", repeticoes
            )
            taxas.append(100 * taxa)

        curva.append([novos, *taxas])

    # Tabela de custo: compara arquivos de 1, 4 e 8 blocos.
    custos = []
    for politica in politicas:
        nome = "FAT" if politica == "fat" else "i-node"

        for modo in ("Simples · HDD", "Segura · HDD", "Simples · SSD"):
            for tamanho in (1, 4, 8):
                tempo_total = 0.0

                for _ in range(repeticoes):
                    sistema = novo_sistema(politica, blocos, 8)
                    disco = sistema.politica.disco
                    disco.ssd = modo == "Simples · SSD"

                    conteudo = "x" * (tamanho * disco.tamanho_bloco)
                    sistema.criar("alvo", conteudo)

                    antes_escritas = disco.escritas
                    antes_trim = disco.trims

                    inicio = perf_counter()
                    sistema.apagar("alvo", seguro=(modo == "Segura · HDD"))
                    tempo_total += perf_counter() - inicio

                    escritas = disco.escritas - antes_escritas
                    trims = disco.trims - antes_trim

                tempo_ms = 1000 * tempo_total / repeticoes
                custos.append([nome, modo, tamanho, escritas, trims, tempo_ms])

    return {"curva": curva, "custos": custos}


def resultados():
    linhas = ["RECUPERAÇÃO · 24 rodadas por cenário · arquivos de um bloco",
              "Blocos  Carga inicial  Mídia Até N    FAT    i-node"]
    for capacidade in (16, 32):
        for carga in (0.50, 0.95):
            for ssd in (False, True):
                for novos in (0, 1, 4, 8):
                    taxas = [medir_retorno(p, capacidade, carga, novos, ssd)
                             for p in ("fat", "inode")]
                    linhas.append(f"{capacidade:>6}  {int(capacidade*carga)/capacidade:>12.0%}  "
                                  f"{'SSD' if ssd else 'HDD':>4}  {novos:>5}  "
                                  f"{taxas[0]:>6.1%}  {taxas[1]:>6.1%}")
    linhas += ["", "CUSTO DA EXCLUSÃO · escritas de dados e TRIM por operação",
               "Política  Modo       Blocos  Escritas  TRIM  Tempo (ms)"]
    for p in ("fat", "inode"):
        for modo in ("simples", "segura", "TRIM"):
            for n in (1, 4, 8):
                s = novo_sistema(p)
                d = s.politica.disco
                d.ssd = modo == "TRIM"
                s.criar("alvo", "x" * (n * d.tamanho_bloco))
                antes = d.escritas
                t = perf_counter()
                s.apagar("alvo", seguro=modo == "segura")
                ms = (perf_counter() - t) * 1000
                linhas.append(f"{p:<8}  {modo:<8}  {n:>6}  {d.escritas-antes:>8}  {d.trims:>4}  {ms:>10.4f}")
    return "\n".join(linhas)


def grafico():
    import matplotlib.pyplot as plt

    novos = list(range(9))
    fig, eixos = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for eixo, ssd in zip(eixos, (False, True)):
        for p, marcador, estilo in [("fat", "o", "-"), ("inode", "x", "--")]:
            valores = [100 * medir_retorno(p, 32, 0.75, n, ssd) for n in novos]
            eixo.plot(novos, valores, linestyle=estilo, marker=marcador,
                      fillstyle="none", label=p)
        eixo.set(title="SSD com TRIM" if ssd else "HDD", xlabel="Novos arquivos", ylim=(-3, 103))
        eixo.legend()
        eixo.grid(alpha=0.2)
    eixos[0].set_ylabel("Recuperações bem-sucedidas (%)")
    fig.suptitle("Disco de 32 blocos · ocupação inicial de 75% · 24 repetições")
    fig.tight_layout()
    plt.show()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--grafico", action="store_true")
    args = parser.parse_args()
    if args.grafico:
        try:
            grafico()
        except ImportError:
            parser.exit(1, "O gráfico opcional requer matplotlib. A tabela usa só Python.\n")
    else:
        print(resultados())
