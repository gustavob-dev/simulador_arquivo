const Tema = (() => {
  const chave = "simulador.tema";
  const sistema = window.matchMedia("(prefers-color-scheme: dark)");
  const modos = ["sistema", "claro", "escuro"];
  let modo = "sistema";

  try {
    const salvo = localStorage.getItem(chave);
    if (modos.includes(salvo)) modo = salvo;
  } catch {}

  function aplicar() {
    const escuro = modo === "escuro" || (modo === "sistema" && sistema.matches);
    document.documentElement.dataset.tema = escuro ? "escuro" : "claro";
  }

  function escolher(valor) {
    if (!modos.includes(valor)) return;
    modo = valor;
    try { localStorage.setItem(chave, modo); } catch {}
    aplicar();
  }

  sistema.addEventListener("change", aplicar);
  aplicar();
  return { atual: () => modo, escolher };
})();
