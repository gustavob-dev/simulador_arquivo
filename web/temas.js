const Tema = (() => {
  const chave = "simulador.tema";
  const sistema = window.matchMedia("(prefers-color-scheme: dark)");
  const modosValidos = ["sistema", "claro", "escuro"];

  let modo = "sistema";

  try {
    const salvo = localStorage.getItem(chave);
    if (modosValidos.includes(salvo)) {
      modo = salvo;
    }
  } catch {
    // O tema continua funcionando se o navegador bloquear o armazenamento.
  }

  function aplicar() {
    const usarEscuro =
      modo === "escuro" || (modo === "sistema" && sistema.matches);

    document.documentElement.dataset.tema = usarEscuro ? "escuro" : "claro";
  }

  function escolher(valor) {
    if (!modosValidos.includes(valor)) return;

    modo = valor;

    try {
      localStorage.setItem(chave, modo);
    } catch {
      // A escolha ainda vale para a página aberta.
    }

    aplicar();
  }

  sistema.addEventListener("change", aplicar);
  aplicar();

  return {
    atual: () => modo,
    escolher
  };
})();