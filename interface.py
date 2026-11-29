import shlex
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from comados.terminal import Terminal, ajuda, novo_sistema
from experimentos import resultados


class Aplicacao:
    def __init__(self, raiz, politica="fat", blocos=32, tamanho=8):
        self.raiz = raiz
        self.terminal = Terminal(novo_sistema(politica, blocos, tamanho))
        raiz.title("Simulador de arquivos")
        raiz.geometry("980x720")
        raiz.minsize(720, 560)
        corpo = ttk.Frame(raiz, padding=14)
        corpo.pack(fill="both", expand=True)
        topo = ttk.Frame(corpo)
        topo.pack(fill="x")
        ttk.Label(topo, text="Disco virtual", font=("TkDefaultFont", 17, "bold")).pack(side="left")
        for texto, acao in [("Novo disco", self.novo), ("Comandos", lambda: self.janela("Comandos", ajuda())),
                            ("Experimentos", self.experimentos)]:
            ttk.Button(topo, text=texto, command=acao).pack(side="right", padx=3)
        self.status = ttk.Label(corpo)
        self.status.pack(anchor="w", pady=8)
        meio = ttk.Panedwindow(corpo, orient="horizontal")
        meio.pack(fill="both", expand=True)
        esquerdo = ttk.Frame(meio)
        direito = ttk.Frame(meio)
        meio.add(esquerdo, weight=2)
        meio.add(direito, weight=3)
        ttk.Label(esquerdo, text="Diretório atual").pack(anchor="w")
        self.arquivos = tk.Listbox(esquerdo, exportselection=False, height=7)
        self.arquivos.pack(fill="both", expand=True, padx=(0, 8))
        self.arquivos.bind("<Double-1>", self.abrir)
        self.arquivos.bind("<Return>", self.abrir)
        barra = ttk.Frame(esquerdo)
        barra.pack(fill="x", pady=3)
        ttk.Button(barra, text="Subir", command=lambda: self.rodar("cd ..")).pack(side="left")
        ttk.Button(barra, text="Detalhes", command=lambda: self.selecionado("info")).pack(side="left")
        ttk.Button(barra, text="Apagar", command=lambda: self.selecionado("apagar")).pack(side="left")
        ttk.Label(esquerdo, text="Lixeira do diretório").pack(anchor="w", pady=(8, 0))
        self.lixeira = tk.Listbox(esquerdo, exportselection=False, height=4)
        self.lixeira.pack(fill="both", expand=True, padx=(0, 8))
        ttk.Button(esquerdo, text="Recuperar selecionado", command=self.recuperar).pack(anchor="w")
        ttk.Label(direito, text="Mapa de blocos").pack(anchor="w")
        self.mapa = ScrolledText(direito, width=32, height=8, font="TkFixedFont", wrap="none")
        self.mapa.pack(fill="both", expand=True)
        ttk.Label(direito, text="# ocupado     ~ livre com resíduos     . vazio").pack(anchor="w")
        for tag, cor in (("ocupado", "#145745"), ("residuo", "#844000"), ("vazio", "#505860")):
            self.mapa.tag_configure(tag, foreground=cor)
        self.metricas = ttk.Label(corpo)
        self.metricas.pack(anchor="w", pady=5)
        ttk.Label(corpo, text="Terminal").pack(anchor="w")
        self.log = ScrolledText(corpo, height=7, width=48, wrap="word", font="TkFixedFont")
        self.log.pack(fill="both", expand=True)
        self.log.insert("end", 'Comece com: criar aula "Sistemas Operacionais"\nDepois execute: apagar aula\n')
        self.log.configure(state="disabled")
        linha = ttk.Frame(corpo)
        linha.pack(fill="x", pady=(6, 0))
        self.entrada = ttk.Entry(linha)
        self.entrada.pack(side="left", fill="x", expand=True)
        self.entrada.bind("<Return>", lambda e: self.digitar())
        ttk.Button(linha, text="Executar", command=self.digitar).pack(side="right", padx=(6, 0))
        self.atualizar()
        self.entrada.focus_set()

    def digitar(self):
        linha = self.entrada.get()
        if linha.strip():
            self.entrada.delete(0, "end")
            self.rodar(linha)

    def rodar(self, linha):
        resposta = self.terminal.executar(linha)
        self.log.configure(state="normal")
        self.log.insert("end", f"\n› {linha}\n{resposta}\n")
        self.log.see("end")
        self.log.configure(state="disabled")
        if self.terminal.sair:
            self.raiz.destroy()
        else:
            self.atualizar()

    def atualizar(self):
        s = self.terminal.sistema
        d = s.politica.disco
        self.status.configure(text=f"{type(s.politica).__name__}   ·   "
                              f"{'SSD com TRIM' if d.ssd else 'HDD'}   ·   "
                              f"{d.quantidade_blocos} blocos × {d.tamanho_bloco} bytes   ·   {s.usuario}   ·   {s.atual}")
        for lista, itens in ((self.arquivos, s.listar()), (self.lixeira, s.lixeira())):
            lista.delete(0, "end")
            for item in itens:
                lista.insert("end", item)
        self.mapa.configure(state="normal")
        self.mapa.delete("1.0", "end")
        for i, bloco in enumerate(d.blocos):
            self.mapa.insert("end", f"{i:02} {bloco}  ", bloco.estado)
            if (i + 1) % 6 == 0:
                self.mapa.insert("end", "\n")
        self.mapa.configure(state="disabled")
        self.metricas.configure(text=f"Leituras: {d.leituras}     Escritas: {d.escritas}     "
                                f"Blocos liberados por TRIM: {d.trims}")

    def selecionado(self, comando):
        selecao = self.arquivos.curselection()
        if selecao:
            nome = self.arquivos.get(selecao[0])
            self.rodar(f"{comando} {shlex.quote(nome)}")

    def abrir(self, evento):
        selecao = self.arquivos.curselection()
        if selecao:
            nome = self.arquivos.get(selecao[0])
            self.selecionado("cd" if nome.endswith("/") else "ler")

    def recuperar(self):
        selecao = self.lixeira.curselection()
        if selecao:
            self.rodar("recuperar " + shlex.quote(self.lixeira.get(selecao[0])))

    def janela(self, titulo, conteudo):
        janela = tk.Toplevel(self.raiz)
        janela.title(titulo)
        caixa = ScrolledText(janela, width=76, height=26, font="TkFixedFont")
        caixa.pack(fill="both", expand=True)
        caixa.insert("1.0", conteudo)
        caixa.configure(state="disabled")

    def experimentos(self):
        self.raiz.configure(cursor="watch")
        self.raiz.update_idletasks()
        try:
            self.janela("Experimentos em discos independentes", resultados())
        finally:
            self.raiz.configure(cursor="")

    def novo(self):
        janela = tk.Toplevel(self.raiz)
        janela.title("Novo disco")
        form = ttk.Frame(janela, padding=14)
        form.pack()
        variaveis = [tk.StringVar(value=v) for v in ("fat", "32", "8")]
        for i, titulo in enumerate(("Política", "Quantidade de blocos", "Bytes por bloco")):
            ttk.Label(form, text=titulo).grid(row=i, column=0, sticky="w", pady=3)
            campo = (ttk.Combobox(form, values=("fat", "inode"), state="readonly", textvariable=variaveis[i])
                     if i == 0 else ttk.Entry(form, textvariable=variaveis[i]))
            campo.grid(row=i, column=1)

        def criar():
            try:
                politica, n, b = [v.get() for v in variaveis]
                n, b = int(n), int(b)
                if not 1 <= n <= 4096 or not 1 <= b <= 65536:
                    raise ValueError("Use 1–4096 blocos e 1–65536 bytes por bloco.")
                novo = novo_sistema(politica, n, b)
            except ValueError as erro:
                messagebox.showerror("Dimensões inválidas", str(erro), parent=janela)
                return
            if messagebox.askyesno("Novo disco", "Descartar o disco virtual atual e iniciar outro?", parent=janela):
                self.terminal = Terminal(novo)
                self.log.configure(state="normal")
                self.log.delete("1.0", "end")
                self.log.configure(state="disabled")
                janela.destroy()
                self.atualizar()

        ttk.Button(form, text="Criar disco", command=criar).grid(row=3, columnspan=2, pady=6)


def iniciar(politica, blocos, tamanho):
    raiz = tk.Tk()
    Aplicacao(raiz, politica, blocos, tamanho)
    raiz.mainloop()
