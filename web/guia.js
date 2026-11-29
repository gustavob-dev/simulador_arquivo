"use strict";

(() => {
  const grupos = {
    "Arquivos": [
      ["criar", "Cria um arquivo no diretório atual.", 'criar roteiro.txt "ABCDEFGHIJKLMNOP"'],
      ["ls", "Lista os arquivos e as pastas do diretório atual."],
      ["ler", "Lê o conteúdo inteiro ou um trecho indicado em bytes.", "ler notas.txt"],
      ["ler_seq", "Lê a partir do cursor e avança pelos bytes lidos.", "ler_seq notas.txt 8"],
      ["posicionar", "Move o cursor até a posição indicada em bytes.", "posicionar notas.txt 4"],
      ["escrever", "Grava o texto a partir do cursor atual.", 'escrever notas.txt "NOVO"'],
      ["escrever_em", "Grava o texto a partir de uma posição em bytes.", 'escrever_em notas.txt 8 "1234"'],
      ["info", "Mostra tamanho, dono, permissões e blocos.", "info notas.txt"],
      ["apagar", "Libera os blocos e remove a entrada do diretório.", "apagar notas.txt"],
      ["apagar_seguro", "Sobrescreve os blocos antes de liberar o espaço.", "apagar_seguro notas.txt"]
    ],
    "Diretórios e permissões": [
      ["mkdir", "Cria uma pasta no diretório atual.", "mkdir exemplos"],
      ["cd", "Muda o diretório atual.", "cd /aulas"],
      ["pwd", "Mostra o caminho do diretório atual."],
      ["permissao", "O dono define o proprietário e as permissões de leitura e escrita.", "permissao notas.txt aluno r-"],
      ["usuario", "Troca o usuário ativo da simulação.", "usuario visitante"]
    ],
    "Recuperação e disco": [
      ["recuperar", "Tenta restaurar um arquivo apagado a partir dos blocos originais.", "recuperar notas.txt"],
      ["lixeira", "Lista os candidatos à recuperação no diretório atual."],
      ["mapa", "Mostra quais blocos estão ocupados, vazios ou com resíduo."],
      ["modo", "Escolhe HDD ou SSD para as próximas exclusões.", "modo ssd"],
      ["queda", "Interrompe uma escrita simulada após o primeiro bloco.", 'queda notas.txt "NOVO"'],
      ["reiniciar", "Desfaz a escrita interrompida e restaura o estado anterior."]
    ],
    "Sessão e métricas": [
      ["estatisticas", "Mostra leituras, escritas, TRIM e dados da última operação."],
      ["ajuda", "Lista os comandos e sua sintaxe."],
      ["sair", "Encerra a sessão do terminal. Um novo disco inicia outra sessão."]
    ]
  };

  const painel = $("guia-comandos");
  const busca = $("busca-guia");
  const aviso = $("aviso-guia");
  const lista = $("grupos-guia");
  const linkSimulador = document.querySelector('nav a[href="#simulador"]');
  let usos, carregando = false, exemploPendente = null;

  function normalizar(valor) {
    return valor.toLocaleLowerCase("pt-BR").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replaceAll("_", " ").trim();
  }

  function usar(exemplo) {
    exemploPendente = exemplo;
    location.hash = "simulador";
  }

  async function copiar(codigo, botao) {
    try {
      await navigator.clipboard.writeText(codigo.textContent);
      aviso.textContent = "Exemplo copiado: " + codigo.textContent;
      botao.textContent = "✓";
    } catch {
      const trecho = document.createRange();
      trecho.selectNodeContents(codigo);
      const selecao = window.getSelection();
      selecao.removeAllRanges();
      selecao.addRange(trecho);
      aviso.textContent = "Exemplo selecionado. Use o comando Copiar do navegador.";
      botao.textContent = "Copiar seleção";
    }
  }

  function cartao(nome, descricao, exemplo) {
    const card = el("article", undefined, "guia-card");
    const codigo = el("code", exemplo);
    const copia = button("⧉", () => copiar(codigo, copia), "guia-copiar");
    copia.setAttribute("aria-label", "Copiar exemplo de " + nome);
    copia.title = "Copiar exemplo";
    const linha = el("div", undefined, "guia-exemplo");
    linha.append(codigo, copia);
    const usarBotao = button("Usar no terminal", () => usar(exemplo));
    usarBotao.setAttribute("aria-label", "Usar no terminal: " + exemplo);
    card.append(el("h3", nome), el("p", descricao),
      el("span", "Sintaxe", "eyebrow"), el("code", (nome + " " + usos[nome]).trim(), "guia-sintaxe"),
      el("span", "Exemplo", "eyebrow"), linha, usarBotao);
    return card;
  }

  function filtrar() {
    if (!usos) return;
    const termo = normalizar(busca.value);
    const secoes = [];
    let total = 0;
    for (const [titulo, comandos] of Object.entries(grupos)) {
      const grade = el("div", undefined, "guia-grade");
      for (const [nome, descricao, exemplo = nome] of comandos) {
        if (!Object.hasOwn(usos, nome)) continue;
        if (!normalizar([titulo, nome, descricao, usos[nome], exemplo].join(" ")).includes(termo)) continue;
        grade.append(cartao(nome, descricao, exemplo));
      }
      const qtd = grade.childElementCount;
      if (!qtd) continue;
      const secao = el("section", undefined, "guia-grupo");
      const cab = el("h2", titulo);
      cab.append(el("small", qtd + (qtd === 1 ? " comando" : " comandos")));
      secao.append(cab, grade);
      secoes.push(secao);
      total += qtd;
    }
    lista.replaceChildren(...secoes);
    aviso.textContent = termo ? (total ? total + (total === 1 ? " comando encontrado." : " comandos encontrados.") : "Nenhum comando encontrado. Tente outro termo.") : "";
  }

  async function carregar() {
    if (usos || carregando) return;
    carregando = true;
    aviso.textContent = "Carregando comandos…";
    lista.replaceChildren();
    try {
      usos = await getJSON("/api/guia");
      filtrar();
    } catch {
      aviso.textContent = "Não foi possível carregar os comandos do servidor.";
      lista.append(button("Tentar novamente", carregar));
    } finally {
      carregando = false;
    }
  }

  function mostrar(moverFoco) {
    const noGuia = location.hash === "#guia-comandos";
    painel.hidden = !noGuia;
    $("simulador").hidden = noGuia;
    document.querySelector(".config").hidden = noGuia;
    for (const [link, ativo] of [[$("guia"), noGuia], [linkSimulador, !noGuia]]) {
      link.classList.toggle("current", ativo);
      if (ativo) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    const atual = noGuia ? painel : $("simulador");
    const atalho = document.querySelector(".skip");
    atalho.href = "#" + atual.id;
    atalho.textContent = noGuia ? "Pular para o guia" : "Pular para o simulador";
    document.title = noGuia ? "Guia de comandos · Simulador de Arquivos" : "Simulador de Arquivos";
    if (noGuia) carregar();
    if (!noGuia && exemploPendente !== null) {
      if ($("terminalBody").hidden) $("collapse").click();
      $("linha").value = exemploPendente;
      exemploPendente = null;
      $("linha").focus();
    } else if (moverFoco) {
      atual.focus();
    }
  }

  busca.addEventListener("input", filtrar);
  window.addEventListener("hashchange", () => mostrar(true));
  mostrar(false);
})();
