import argparse

from comados.terminal import Terminal, novo_sistema


def main():
    parser = argparse.ArgumentParser(description="Simulador de arquivos em RAM")
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument("--web", action="store_true", help="Abrir a versão web local")
    parser.add_argument("--porta", type=int, default=8000)
    parser.add_argument("--sem-navegador", action="store_true")
    modos.add_argument("--terminal", action="store_true", help="Usar somente o terminal")
    parser.add_argument("--politica", choices=("fat", "inode"))
    parser.add_argument("--blocos", type=int, default=32)
    parser.add_argument("--tamanho", type=int, default=8, help="Bytes por bloco")
    args = parser.parse_args()
    if not (1 <= args.blocos <= 4096 and 1 <= args.tamanho <= 65536):
        parser.error("Use 1–4096 blocos e 1–65536 bytes por bloco.")
    if args.web:
        from servidor_web import iniciar
        if not 0 <= args.porta <= 65535:
            parser.error("Porta inválida.")
        iniciar(args.porta, not args.sem_navegador)
        return
    if not args.terminal:
        try:
            from interface import iniciar
            from tkinter import TclError
        except ImportError:
            parser.exit(1, "Tkinter indisponível. Execute main.py --terminal.\n")
        try:
            iniciar(args.politica or "fat", args.blocos, args.tamanho)
        except TclError as erro:
            parser.exit(1, f"Falha ao abrir a janela: {erro}. Use --terminal.\n")
        return
    politica = args.politica
    if politica is None:
        try:
            politica = "inode" if input("Política [1 FAT / 2 i-node]: ").strip() == "2" else "fat"
        except (KeyboardInterrupt, EOFError):
            return
    terminal = Terminal(novo_sistema(politica, args.blocos, args.tamanho))
    print("Digite ajuda para ver os comandos.")
    while not terminal.sair:
        try:
            linha = input(f"{terminal.sistema.atual}> ")
        except (KeyboardInterrupt, EOFError):
            break
        print(terminal.executar(linha))


if __name__ == "__main__":
    main()