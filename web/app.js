"use strict";

const $ = id => document.getElementById(id);

const paths = {
  plus: "M12 5v14M5 12h14",
  folder: "M3 7V5h7l2 2h9v12H3z",
  file: "M6 3h8l4 4v14H6zM14 3v5h4",
  grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  list: "M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1",
  undo: "M4 5v6h6M4 11a8 8 0 1 1 1.5 6",
  terminal: "m4 5 6 6-6 6M12 18h8",
  monitor: "M3 4h18v13H3zM8 21h8M12 17v4",
  sun: "M12 8a4 4 0 1 1 0 8 4 4 0 1 1 0-8M12 1v3M12 20v3M1 12h3M20 12h3M4 4l2 2M18 18l2 2M4 20l2-2M18 6l2-2",
  moon: "M20 16A9 9 0 0 1 8 4a9 9 0 1 0 12 12z",
  trash: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7",
  info: "M12 2a10 10 0 1 1 0 20 10 10 0 1 1 0-20M12 11v6M12 7v1"
};

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");

  const path = document.createElementNS(svg.namespaceURI, "path");
  const attributes = {
    d: paths[name],
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "1.65",
    "stroke-linejoin": "round",
    "stroke-linecap": "round"
  };

  for (const [key, value] of Object.entries(attributes)) {
    path.setAttribute(key, value);
  }

  svg.append(path);
  return svg;
}

function el(tag, text, cls) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  return element;
}

function button(label, action, cls = "", symbol) {
  const element = el("button", label, cls);
  element.type = "button";
  element.onclick = action;
  if (symbol) element.prepend(icon(symbol));
  return element;
}

async function getJSON(url, opts) {
  const response = await fetch(url, opts);
  const data = await response.json();

  if (!response.ok) {
    const error = new Error(data.erro || "Falha no servidor.");
    error.status = response.status;
    throw error;
  }

  return data;
}

// Cabeçalho compartilhado pelo Simulador, Guia e Experimentos.
document.querySelectorAll("[data-icon]").forEach(element => {
  element.replaceWith(icon(element.dataset.icon));
});

const themeTitles = { sistema: "sistema", claro: "Claro", escuro: "Escuro" };
const themeIcons = { sistema: "monitor", claro: "sun", escuro: "moon" };

function paintTheme() {
  const mode = Tema.atual();
  $("themeButton").replaceChildren(icon(themeIcons[mode]), "Tema: " + themeTitles[mode]);
  document.querySelector(`input[name="tema"][value="${mode}"]`).checked = true;
}

function themeOpen(open, restore = false) {
  $("themes").hidden = !open;
  $("themeButton").setAttribute("aria-expanded", String(open));
  if (open) $("themes").querySelector(":checked").focus();
  if (restore) $("themeButton").focus();
}

paintTheme();

$("themeButton").onclick = () => themeOpen($("themes").hidden);

$("themes").addEventListener("change", event => {
  Tema.escolher(event.target.value);
  paintTheme();
  themeOpen(false, true);
});

$("themes").addEventListener("click", event => {
  if (event.target.matches("input:checked") && Tema.atual() === event.target.value) {
    themeOpen(false, true);
  }
});

document.addEventListener("pointerdown", event => {
  if (!event.target.closest(".theme-box")) themeOpen(false);
});

document.addEventListener("focusin", event => {
  if (!event.target.closest(".theme-box")) themeOpen(false);
});

document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !$("themes").hidden) themeOpen(false, true);
});

// Experimentos usa o cabeçalho acima. O disco e o terminal estão no index.html.
if ($("simulador")) iniciarSimulador();

function iniciarSimulador() {
  let state;
  let fileName = "notas.txt";
  let trash = false;
  let asList = false;
  let activeBlock = 0;
  let page = 0;
  let busy = false;

  const pageSize = 64;
  const names = {
    ocupado: "Ocupado",
    residuo: "Livre com resíduo",
    vazio: "Livre e vazio"
  };
  const signs = { ocupado: "#", residuo: "~", vazio: "." };
  const pad = value => String(value).padStart(2, "0");
  const quote = value => "'" + String(value).replaceAll("'", "'\\''") + "'";
  const line = (cmd, ...args) => [cmd, ...args.map(quote)].join(" ");
  const selected = () => state.arquivos.find(f => !f.pasta && f.nome === fileName);

  function notice(text) {
    $("message").textContent = text;
  }

  async function send(path, body, onSuccess) {
    if (!state || busy) {
      return { ok: false, saida: "Aguarde a operação em andamento." };
    }

    busy = true;
    try {
      const result = await getJSON("/api/" + path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...body, revisao: state.revisao })
      });

      const oldPath = state.caminho;
      state = result.estado;

      if (oldPath !== state.caminho) {
        trash = false;
        fileName = "";
        page = activeBlock = 0;
      }

      if (result.ok && onSuccess) onSuccess(result);
      draw();
      return result;
    } catch (error) {
      if (error.status === 409) {
        state = await getJSON("/api/estado");
        draw();
      }
      notice(error.message);
      return { ok: false, saida: error.message };
    } finally {
      busy = false;
    }
  }

  const run = (cmd, onSuccess) => send("comando", { linha: cmd }, onSuccess);

  function press(id, active) {
    $(id).setAttribute("aria-pressed", String(active));
  }

  function selectFile(name) {
    fileName = name;
    const file = selected();
    if (file?.blocos.length) {
      activeBlock = file.blocos[0];
      page = Math.floor(activeBlock / pageSize);
    }
  }

  function crumb() {
    const bar = $("breadcrumb");
    bar.replaceChildren(button("Disco", () => run(line("cd", "/"))));

    let path = "";
    for (const part of state.caminho.split("/").filter(Boolean)) {
      path += "/" + part;
      const destination = path;
      bar.append(" › ", button(part, () => run(line("cd", destination))));
    }
  }

  function recover(name) {
    return run(line("recuperar", name), () => {
      trash = false;
      selectFile(name);
    });
  }

  function fileRows() {
    const rows = $("rows");
    rows.replaceChildren();

    const items = trash ? state.lixeira.map(nome => ({ nome })) : state.arquivos;
    $("ativos").querySelector("b").textContent = state.arquivos.length;
    $("apagados").querySelector("b").textContent = state.lixeira.length;
    press("ativos", !trash);
    press("apagados", trash);

    for (const file of items) {
      const row = el("tr");
      if (!trash && selected()?.nome === file.nome) row.className = "selected";

      const first = el("td");
      const last = el("td");

      const choose = () => {
        if (file.pasta) return run(line("cd", file.nome));
        if (trash) return recover(file.nome);

        selectFile(file.nome);
        fileRows();
        details();
        map();
        [...rows.querySelectorAll(".file-name")]
          .find(item => item.textContent === file.nome)?.focus();
      };

      first.append(button(file.nome, choose, "file-name", file.pasta ? "folder" : "file"));
      last.append(button(trash ? "Recuperar" : "Abrir", () => {
        if (trash) return recover(file.nome);
        if (file.pasta) return choose();
        return read(file.nome);
      }, "link"));

      row.append(
        first,
        el("td", file.pasta ? "Pasta" : "Texto"),
        el("td", file.bytes === undefined ? "—" : file.bytes + " B", "size"),
        last
      );
      rows.append(row);
    }

    if (!items.length) {
      const cell = el("td", trash ? "Nenhum arquivo recuperável neste diretório." : "Diretório vazio.", "empty");
      cell.colSpan = 4;
      const row = el("tr");
      row.append(cell);
      rows.append(row);
    }
  }

  function details() {
    const box = $("details");
    box.replaceChildren();
    const file = selected();

    if (!file || trash) {
      box.append(el("p", trash
        ? "Selecione Recuperar para restaurar um candidato."
        : "Selecione um arquivo para consultar seus detalhes.", "muted"));
      return;
    }

    const head = el("div", undefined, "file-head");
    const symbol = el("span", undefined, "iconbox");
    symbol.append(icon("file"));

    const title = el("div");
    title.append(
      el("span", "Arquivo selecionado", "eyebrow"),
      el("h3", file.nome),
      el("div", file.caminho, "mono")
    );
    head.append(symbol, title, el("span", "Ativo", "badge"));

    const dl = el("dl", undefined, "meta");
    const ids = file.blocos.map(pad);
    const allocation = file.inode === null
      ? "FAT → " + [...ids, "FIM"].join(" → ")
      : "i-node " + file.inode + " → [" + ids.join(", ") + "]";

    const fields = [
      ["Tamanho", file.bytes + " bytes"],
      ["Dono", file.dono],
      ["Permissões", (file.leitura ? "r" : "-") + (file.escrita ? "w" : "-")],
      ["Blocos", allocation]
    ];

    for (const [name, value] of fields) {
      const pair = el("div");
      pair.append(el("dt", name), el("dd", value));
      dl.append(pair);
    }

    const actions = el("div", undefined, "actions");
    actions.append(
      button("Ler conteúdo", () => read(file.nome), "", "file"),
      button("Apagar", async () => {
        await run(line("apagar", file.nome));
        $("apagados").focus();
      }, "link danger", "trash"),
      button("Mais ações …", () => more(file), "link more")
    );

    box.append(head, dl, actions);
  }

  function description(index) {
    const [status, owner] = state.blocos[index];
    const filename = owner ? " de " + owner.split("/").pop() : "";
    return "Bloco " + pad(index) + filename + ". " + names[status] + ".";
  }

  function blockInfo() {
    $("blockInfo").replaceChildren(icon("info"), description(activeBlock));
  }

  function map() {
    const cells = $("cells");
    cells.replaceChildren();
    cells.className = asList ? "list" : "grid";
    press("grade", !asList);
    press("lista", asList);

    const count = state.blocos.length;
    activeBlock = Math.min(activeBlock, count - 1);
    page = Math.min(page, Math.ceil(count / pageSize) - 1);

    const start = page * pageSize;
    const end = Math.min(count, start + pageSize);
    const ids = new Set(trash ? [] : selected()?.blocos || []);
    $("range").textContent = count + " blocos · índices " + pad(start) + "–" + pad(end - 1);

    let body;
    if (asList) {
      const table = el("table");
      const thead = el("thead");
      const row = el("tr");
      for (const label of ["Bloco", "Estado", "Arquivo associado"]) {
        row.append(el("th", label));
      }
      thead.append(row);
      body = el("tbody");
      table.append(thead, body);
      cells.append(table);
    }

    for (let i = start; i < end; i++) {
      const [status, owner] = state.blocos[i];

      if (asList) {
        const row = el("tr");
        const cell = el("td");
        cell.append(button(pad(i), () => {
          activeBlock = i;
          blockInfo();
        }, "link"));
        row.append(cell, el("td", signs[status] + " " + names[status]), el("td", owner || "—"));
        body.append(row);
        continue;
      }

      const block = button("", () => {
        activeBlock = i;
        blockInfo();
      }, "cell " + status + (ids.has(i) ? " selected" : ""));

      block.dataset.index = i;
      block.setAttribute("aria-label", description(i));
      block.tabIndex = i === activeBlock ? 0 : -1;
      block.append(el("span", pad(i)), el("em", signs[status]));

      block.onfocus = () => {
        cells.querySelectorAll("[tabindex='0']").forEach(item => item.tabIndex = -1);
        block.tabIndex = 0;
        activeBlock = i;
        blockInfo();
      };
      cells.append(block);
    }

    const pages = $("pages");
    pages.replaceChildren();

    if (count > pageSize) {
      for (const [label, step] of [["Faixa anterior", -1], ["Próxima faixa", 1]]) {
        const control = button(label, () => {
          page += step;
          activeBlock = page * pageSize;
          map();
          $("cells").querySelector("button")?.focus();
        });
        control.disabled = page + step < 0 || (page + step) * pageSize >= count;
        pages.append(control);
      }
    }

    blockInfo();
  }

  $("cells").onkeydown = event => {
    if (asList || !event.target.classList.contains("cell")) return;

    const columns = getComputedStyle($("cells")).gridTemplateColumns.split(" ").length;
    const steps = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -columns, ArrowDown: columns };
    if (!(event.key in steps)) return;

    event.preventDefault();
    activeBlock = Math.max(0, Math.min(state.blocos.length - 1, activeBlock + steps[event.key]));
    const nextPage = Math.floor(activeBlock / pageSize);

    if (page !== nextPage) {
      page = nextPage;
      map();
    }
    $("cells").querySelector(`[data-index="${activeBlock}"]`).focus();
  };

  function draw() {
    $("politica").textContent = state.politica;
    press("hdd", !state.ssd);
    press("ssd", state.ssd);

    const count = state.blocos.length;
    const width = state.largura;
    $("capacidade").textContent = `${count} blocos × ${width} B · ${count * width} B`;

    const user = $("usuario");
    user.replaceChildren();
    for (const name of new Set(["aluno", "visitante", state.usuario])) {
      user.add(new Option(name, name, false, name === state.usuario));
    }

    crumb();
    fileRows();
    details();
    map();
    notice(state.mensagem);

    $("writes").textContent = state.ultima?.[2] || 0;
    $("freed").textContent = state.liberados;

    const historyBox = $("history");
    historyBox.replaceChildren();
    for (const [cmd, output] of state.historico) {
      const item = el("p");
      item.append(el("span", "$ " + cmd, "prompt"), "\n" + output);
      historyBox.append(item);
    }
    historyBox.scrollTop = historyBox.scrollHeight;
  }

  function openDialog(title) {
    $("dialogTitle").textContent = title;
    const body = $("dialogBody");
    body.replaceChildren();
    if (!$("dialog").open) $("dialog").showModal();
    return body;
  }

  function showText(title, text) {
    openDialog(title).append(el("pre", text || "(vazio)"));
  }

  function closeDialog() {
    $("dialog").close();
  }

  $("fechar").onclick = closeDialog;
  $("dialog").addEventListener("close", () => {
    if (document.activeElement === document.body) $("criar").focus();
  });

  async function read(name) {
    const result = await run(line("ler", name));
    showText(name, result.saida);
  }

  function form(title, fields, submitLabel, action, opts = {}) {
    const body = openDialog(title);
    const formElement = el("form");
    const inputs = {};

    if (opts.note) formElement.append(el("p", opts.note));

    for (const field of fields) {
      const label = el("label", field.label);
      const input = el(field.options ? "select" : field.multi ? "textarea" : "input");

      if (field.options) {
        for (const item of field.options) input.add(new Option(item, item));
      } else if (!field.multi) {
        input.type = field.type || "text";
      }

      if (field.min !== undefined) input.min = field.min;
      if (field.max !== undefined) input.max = field.max;
      input.required = field.required !== false;
      input.value = field.value ?? input.value;
      input.name = field.key;
      inputs[field.key] = input;

      label.append(input);
      formElement.append(label);
    }

    if (opts.preview) {
      const preview = el("p", "", "muted");
      const update = () => { preview.textContent = opts.preview(inputs); };
      formElement.oninput = update;
      update();
      formElement.append(preview);
    }

    const error = el("p", "", "form-error");
    error.setAttribute("role", "alert");

    const controls = el("div", undefined, "form-buttons");
    const cancel = button("Cancelar", closeDialog);
    const submit = el("button", submitLabel, opts.danger ? "danger" : "primary");
    submit.type = "submit";

    controls.append(cancel, submit);
    formElement.append(error, controls);
    body.append(formElement);

    formElement.onsubmit = async event => {
      event.preventDefault();
      submit.disabled = true;

      try {
        const values = Object.fromEntries(
          Object.entries(inputs).map(([key, input]) => [key, input.value])
        );
        const result = await action(values);
        if (result?.ok) closeDialog();
        else error.textContent = result?.saida || "Falha na operação.";
      } catch (err) {
        error.textContent = err.message;
      } finally {
        submit.disabled = false;
      }
    };

    (opts.danger ? cancel : Object.values(inputs)[0] || cancel).focus();
  }

  function more(file) {
    const body = openDialog("Ações · " + file.nome);
    const buttons = el("div", undefined, "buttons");

    buttons.append(
      button("Escrever por posição", () => form("Escrever em " + file.nome, [
        { key: "pos", label: "Posição inicial em bytes", type: "number", min: 0, max: file.bytes, value: "0" },
        { key: "txt", label: "Texto", multi: true }
      ], "Gravar", values => run(line("escrever_em", file.nome, values.pos, values.txt)))),

      button("Permissões", () => form("Permissões de " + file.nome, [
        { key: "dono", label: "Dono", value: file.dono },
        {
          key: "modo",
          label: "Permissões",
          options: ["rw", "r-", "-w", "--"],
          value: (file.leitura ? "r" : "-") + (file.escrita ? "w" : "-")
        }
      ], "Salvar", values => run(line("permissao", file.nome, values.dono, values.modo)))),

      button("Apagar com segurança", () => form(
        "Apagar com segurança", [], "Apagar com segurança",
        () => run(line("apagar_seguro", file.nome)),
        { danger: true, note: `Os ${file.blocos.length} blocos de ${file.nome} serão sobrescritos com zeros.` }
      ), "danger")
    );

    body.append(buttons);
  }

  $("criar").onclick = () => form("Criar arquivo", [
    { key: "nome", label: "Nome do arquivo" },
    { key: "texto", label: "Conteúdo", multi: true, required: false }
  ], "Criar arquivo", values => run(line("criar", values.nome, values.texto), () => {
    trash = false;
    selectFile(values.nome);
  }), {
    preview: fields => {
      const bytes = new TextEncoder().encode(fields.texto.value).length;
      return bytes + " bytes · " + Math.ceil(bytes / state.largura) + " blocos";
    }
  });

  $("pasta").onclick = () => form("Nova pasta", [
    { key: "nome", label: "Nome da pasta" }
  ], "Criar pasta", values => run(line("mkdir", values.nome)));

  $("ativos").onclick = () => { trash = false; fileRows(); details(); map(); };
  $("apagados").onclick = () => { trash = true; fileRows(); details(); map(); };
  $("grade").onclick = () => { asList = false; map(); };
  $("lista").onclick = () => { asList = true; map(); };
  $("hdd").onclick = () => run("modo hdd");
  $("ssd").onclick = () => run("modo ssd");
  $("usuario").onchange = event => run(line("usuario", event.target.value));

  $("trimHelp").onclick = () => showText(
    "HDD e SSD com TRIM",
    "Em HDD, a exclusão simples deixa resíduos nos blocos livres. Em SSD, o TRIM zera os blocos liberados. A mudança vale para as próximas exclusões."
  );

  function resetView(demo) {
    trash = false;
    asList = false;
    page = activeBlock = 0;
    fileName = demo ? "notas.txt" : "";
  }

  $("demo").onclick = () => form(
    "Reiniciar demonstração", [], "Reiniciar",
    () => send("demo", {}, () => resetView(true)),
    { danger: true, note: "Descartar o disco atual e voltar ao exemplo /aulas/notas.txt?" }
  );

  $("novo").onclick = () => form("Novo disco", [
    { key: "politica", label: "Política de alocação", options: ["i-node", "FAT"] },
    { key: "n", label: "Quantidade de blocos", type: "number", min: 1, max: 4096, value: "32" },
    { key: "b", label: "Bytes por bloco", type: "number", min: 1, max: 65536, value: "8" }
  ], "Criar novo disco", values => send("disco", {
    politica: values.politica === "FAT" ? "fat" : "inode",
    blocos: Number(values.n),
    tamanho: Number(values.b)
  }, () => resetView(false)), {
    danger: true,
    note: "O novo disco substitui o disco virtual desta sessão."
  });

  $("stats").onclick = () => {
    const [leituras, escritas, trims] = state.totais;
    const ultima = state.ultima;
    let texto = `Total da sessão\n${leituras} leituras · ${escritas} escritas · ${trims} blocos por TRIM`;

    if (ultima) {
      texto += `\n\nÚltima operação · ${ultima[0]}\n${ultima[1]} leituras · ` +
        `${ultima[2]} escritas · ${ultima[3]} TRIM · ${ultima[4].toFixed(3)} ms`;
    }
    showText("Estatísticas", texto);
  };

  $("collapse").onclick = () => {
    const body = $("terminalBody");
    body.hidden = !body.hidden;
    $("collapse").setAttribute("aria-expanded", String(!body.hidden));
    $("collapseLabel").textContent = body.hidden ? "Expandir" : "Recolher";
  };

  $("commandForm").onsubmit = async event => {
    event.preventDefault();
    if (!state || busy) return;

    const input = $("linha");
    const cmd = input.value;
    if (!cmd.trim()) return;

    const result = await run(cmd);
    if (result.ok && input.value === cmd) input.value = "";
  };

  $("experimentos").onclick = () => location.assign("/experimentos.html");

  getJSON("/api/estado")
    .then(data => {
      state = data;
      draw();

      // Vindo de Experimentos, abre o formulário após carregar a sessão.
      if (location.hash === "#novo-disco") {
        window.history.replaceState(window.history.state, "", "#simulador");
        $("novo").click();
      }
    })
    .catch(error => notice("Falha ao carregar o disco: " + error.message));
}