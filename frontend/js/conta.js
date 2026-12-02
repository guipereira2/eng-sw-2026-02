/* Minha conta: login (HU01 e HU02), assinatura (HU07 a HU11) e compras programadas (HU17 e HU18). */
const assinatura = { estado: "deslogado", dados: null, historico: [] };
const programadas = { estado: "deslogado", lista: [] };

const avisoDaConta = (titulo, texto, botao = "") =>
  `<div class="empty"><h3>${titulo}</h3><p>${texto}</p>${botao}</div>`;

async function carregarAssinatura(silencioso = false){
  if(!auth.usuario){ Object.assign(assinatura, { estado: "deslogado", dados: null, historico: [] }); renderAccount(); return; }
  if(!silencioso){ assinatura.estado = "carregando"; renderAccount(); }
  try {
    const r = await api("GET", "/api/assinaturas/minha");
    assinatura.estado = r.ok ? "ok" : r.status === 404 ? "sem" : "erro";
    assinatura.dados = r.ok ? r.dados : null;
    // Sem assinatura ativa, o histórico ainda pode existir: é o da última, cancelada (HU11).
    const h = r.ok || r.status === 404 ? await api("GET", "/api/assinaturas/minha/historico") : null;
    assinatura.historico = h && h.ok ? h.dados : [];
  } catch { Object.assign(assinatura, { estado: "erro", dados: null, historico: [] }); }
  renderAccount();
}

const TEXTO_DO_HISTORICO = {
  assinou: "Assinatura criada", pausou: "Assinatura pausada", retomou: "Assinatura retomada",
  pulou_caixa: "Caixa pulada", trocou_plano: "Plano trocado", cancelou: "Assinatura cancelada"
};
const logDoHistorico = () => `<div class="log" aria-label="Histórico">${assinatura.historico.slice().reverse()
  .map(h => `<div>${TEXTO_DO_HISTORICO[h.acao] || esc(h.acao)} em ${dataEHora(h.data)}</div>`).join("")}</div>`;

function renderAccount(){
  const a = $("account");
  if(!auth.usuario){
    a.innerHTML = avisoDaConta("Entre para ver sua assinatura", "Acompanhe a entrega da caixa, pause, pule um mês ou troque de plano.",
      `<button class="btn btn-primary" type="button" data-entrar>Entrar</button>`);
    return;
  }
  if(assinatura.estado === "carregando"){ a.innerHTML = avisoDaConta("Carregando sua assinatura...", ""); return; }
  if(assinatura.estado === "erro"){ a.innerHTML = avisoDaConta("Não foi possível carregar sua assinatura", "Tente recarregar a página."); return; }
  if(assinatura.estado !== "ok"){
    a.innerHTML = avisoDaConta("Nenhuma assinatura ainda", "Monte sua caixa e assine para ver aqui o status da entrega e as opções da assinatura.",
      `<a class="btn btn-primary" href="#/clube">Montar minha caixa</a>`) +
      (assinatura.historico.length ? `<h3 class="sub-titulo">Histórico da última assinatura</h3>${logDoHistorico()}` : "");
    return;
  }
  const s = assinatura.dados;
  const label = {ativa: "Ativa", pausada: "Pausada", cancelada: "Cancelada"}[s.status];
  const petTxt = s.pet === "cao" ? `Cão, porte ${s.porte === "medio" ? "médio" : s.porte}` : "Gato";
  const etapa = STAGES.indexOf(s.entrega_atual.status);
  a.innerHTML = `
    <div class="acc-head">
      <h3>Oi, ${esc(primeiroNome(auth.usuario.nome))}! <span class="status st-${s.status}">${label}</span></h3>
    </div>
    <div class="facts">
      <div class="fact"><div class="k">Plano</div><div class="v">${PLANS[s.plano].nome}</div></div>
      <div class="fact"><div class="k">Pet</div><div class="v">${petTxt}</div></div>
      <div class="fact"><div class="k">Valor por caixa</div><div class="v">${brl(Number(s.valor_por_caixa))}</div></div>
      <div class="fact"><div class="k">Próxima caixa</div><div class="v">${s.status === "ativa" ? fmtData(dataDaApi(s.proxima_entrega)) : "Pausada"}</div></div>
    </div>
    <div class="track">
      <h3>Caixa atual</h3>
      ${linhaDoTempo(etapa)}
    </div>
    <div class="actions">
      <button class="btn btn-sm" type="button" data-assinatura="avancar-entrega" ${etapa >= STAGES.length - 1 ? "disabled" : ""}>Avançar status do pedido</button>
      <button class="btn btn-sm" type="button" data-assinatura="${s.status === "pausada" ? "retomar" : "pausar"}">${s.status === "pausada" ? "Retomar assinatura" : "Pausar assinatura"}</button>
      <button class="btn btn-sm" type="button" data-assinatura="pular" ${s.status !== "ativa" ? "disabled" : ""}>Pular próxima caixa</button>
      <select id="aPlanoApi" aria-label="Trocar plano">${Object.entries(PLANS).map(([k, p]) => `<option value="${k}" ${k === s.plano ? "selected" : ""}>Plano ${p.nome.toLowerCase()}</option>`).join("")}</select>
      <button class="btn btn-danger btn-sm" type="button" data-assinatura="cancelar">Cancelar assinatura</button>
    </div>
    ${logDoHistorico()}`;
}

const MENSAGEM_DA_ASSINATURA = {
  "avancar-entrega": s => `Pedido ${s.entrega_atual.status.toLowerCase()}`,
  pausar: () => "Assinatura pausada",
  retomar: s => `Assinatura retomada. Próxima caixa em ${fmtData(dataDaApi(s.proxima_entrega))}`,
  pular: s => `Próxima caixa pulada. Ela chega em ${fmtData(dataDaApi(s.proxima_entrega))}`,
  "trocar-plano": s => `Plano trocado para ${PLANS[s.plano].nome.toLowerCase()}. Vale a partir da próxima cobrança`,
  cancelar: () => "Assinatura cancelada. A caixa já paga ainda será entregue"
};

async function acaoDaAssinatura(acao, controle, corpo){
  controle.disabled = true;
  try {
    const r = await api("POST", `/api/assinaturas/minha/${acao}`, corpo);
    if(r.ok) toast(MENSAGEM_DA_ASSINATURA[acao](r.dados));
    else if(r.status === 401) sessaoExpirou();
    else toast(mensagemDeErro(r, "Não foi possível concluir a ação."));
  } catch {
    toast("Não foi possível falar com o servidor.");
  }
  // Recarrega para trazer o histórico novo (e, depois de cancelar, o "Nenhuma assinatura" com o histórico).
  await carregarAssinatura(true);
}

$("account").addEventListener("click", e => {
  if(e.target.closest("[data-entrar]")){ abrirLogin("entrar"); return; }
  if(!auth.usuario) return;
  const botao = e.target.closest("[data-assinatura]"); if(!botao) return;
  if(botao.dataset.assinatura === "cancelar" && !confirm("Cancelar a assinatura? A caixa já paga ainda será entregue.")) return;
  acaoDaAssinatura(botao.dataset.assinatura, botao);
});
$("account").addEventListener("change", e => {
  if(e.target.id !== "aPlanoApi") return;
  acaoDaAssinatura("trocar-plano", e.target, { plano: e.target.value });
});

/* compras programadas */
async function carregarProgramadas(silencioso = false){
  if(!auth.usuario){ programadas.estado = "deslogado"; programadas.lista = []; renderProgs(); return; }
  if(!silencioso){ programadas.estado = "carregando"; renderProgs(); }
  try {
    const r = await api("GET", "/api/compras-programadas");
    programadas.estado = r.ok ? "ok" : "erro";
    programadas.lista = r.ok ? r.dados : [];
  } catch { programadas.estado = "erro"; programadas.lista = []; }
  renderProgs();
}

function renderProgs(){
  const el = $("progs");
  const aviso = texto => `<p class="aviso">${texto}</p>`;
  if(programadas.estado === "deslogado"){ el.innerHTML = aviso("Entre na sua conta para ver suas compras programadas."); return; }
  if(programadas.estado === "carregando"){ el.innerHTML = aviso("Carregando suas compras programadas..."); return; }
  if(programadas.estado === "erro"){ el.innerHTML = aviso("Não foi possível carregar suas compras programadas. Tente recarregar a página."); return; }
  if(!programadas.lista.length){ el.innerHTML = aviso("Você ainda não tem compras programadas."); return; }
  el.innerHTML = programadas.lista.map(g => `
    <div class="order">
      <div class="ohead"><span>${g.quantidade}× ${esc(g.nome_produto)}</span>${g.status === "pausada" ? `<span class="status st-pausada">Pausada</span>` : ""}</div>
      <div class="oitems">${g.status === "pausada" ? "Pausada" : `Próxima entrega em ${fmtData(dataDaApi(g.proxima_entrega))}`}, a cada ${g.frequencia_dias} dias.</div>
      <div class="prog-actions">
        <select class="freq" data-frequencia="${g.id}" aria-label="Frequência de entrega">${[30, 45, 60].map(v => `<option value="${v}" ${v === g.frequencia_dias ? "selected" : ""}>A cada ${v} dias</option>`).join("")}</select>
        ${g.status === "pausada"
          ? `<button class="btn btn-sm" type="button" data-acao="retomar" data-id="${g.id}">Retomar</button>`
          : `<button class="btn btn-sm" type="button" data-acao="pausar" data-id="${g.id}">Pausar</button>
             <button class="btn btn-sm" type="button" data-acao="pular" data-id="${g.id}">Pular próxima</button>`}
        <button class="btn btn-danger btn-sm" type="button" data-acao="cancelar" data-id="${g.id}">Cancelar</button>
      </div>
    </div>`).join("");
}

const MENSAGEM_DA_ACAO = {
  pausar: () => "Compra programada pausada",
  retomar: g => `Compra programada retomada. Próxima entrega em ${fmtData(dataDaApi(g.proxima_entrega))}`,
  pular: g => `Entrega pulada. Próxima em ${fmtData(dataDaApi(g.proxima_entrega))}`,
  cancelar: () => "Compra programada cancelada"
};

$("progs").addEventListener("change", async e => {
  const seletor = e.target.closest("[data-frequencia]"); if(!seletor) return;
  seletor.disabled = true;
  try {
    const r = await api("POST", `/api/compras-programadas/${seletor.dataset.frequencia}/trocar-frequencia`, { frequencia_dias: Number(seletor.value) });
    if(r.ok) toast(r.dados.status === "pausada"
      ? `Frequência alterada para ${r.dados.frequencia_dias} dias`
      : `Frequência alterada para ${r.dados.frequencia_dias} dias. Próxima entrega em ${fmtData(dataDaApi(r.dados.proxima_entrega))}`);
    else if(r.status === 401) sessaoExpirou();
    else toast(mensagemDeErro(r, "Não foi possível trocar a frequência."));
  } catch {
    toast("Não foi possível falar com o servidor.");
  }
  await carregarProgramadas(true);
});

$("progs").addEventListener("click", async e => {
  const botao = e.target.closest("[data-acao]"); if(!botao) return;
  const acao = botao.dataset.acao;
  if(acao === "cancelar" && !confirm("Cancelar esta compra programada? Não dá para desfazer.")) return;
  botao.disabled = true;
  try {
    const r = await api("POST", `/api/compras-programadas/${botao.dataset.id}/${acao}`);
    if(r.ok) toast(MENSAGEM_DA_ACAO[acao](r.dados));
    else if(r.status === 401) sessaoExpirou();
    else toast(mensagemDeErro(r, "Não foi possível concluir a ação."));
  } catch {
    toast("Não foi possível falar com o servidor.");
  }
  await carregarProgramadas(true);
});

/* login e topo */
function renderContaTopo(){
  const box = $("contaTopo");
  if(auth.usuario){
    box.innerHTML = `<span class="ola">Olá, ${esc(primeiroNome(auth.usuario.nome))}</span><button class="btn btn-sm" type="button" id="sairBtn">Sair</button>`;
    $("sairBtn").onclick = sair;
  } else {
    box.innerHTML = `<button class="btn btn-sm" type="button" id="entrarBtn">Entrar</button>`;
    $("entrarBtn").onclick = () => abrirLogin("entrar");
  }
}

function recarregarConta(){
  renderContaTopo();
  carregarPedidos();
  carregarProgramadas();
  carregarAssinatura();
}

async function carregarUsuario(){
  if(!lerToken()){ auth.usuario = null; renderContaTopo(); return; }
  try {
    const r = await api("GET", "/api/contas/eu");
    if(r.ok) auth.usuario = r.dados;
    else if(r.status === 401){ apagarToken(); auth.usuario = null; } // token expirado ou inválido
  } catch { auth.usuario = null; } // API fora do ar: tenta de novo na próxima vez que a página abrir
  recarregarConta();
}

function sair(){
  apagarToken(); auth.usuario = null; recarregarConta(); toast("Você saiu da sua conta");
}

const ERRO_POR_CAMPO = {
  nome: ["lgNomeErr", "Informe seu nome (até 120 caracteres)."],
  email: ["lgEmailErr", "Informe um e-mail válido, como voce@email.com."],
  senha: ["lgSenhaErr", "A senha precisa ter de 8 a 128 caracteres."]
};

function limparErrosLogin(){ ["lgNomeErr", "lgEmailErr", "lgSenhaErr", "lgErr"].forEach(id => { $(id).textContent = ""; }); }

function mostrarErrosLogin(dados){
  const detail = dados && dados.detail;
  if(Array.isArray(detail)){ // 422 do FastAPI: uma entrada por campo, com o campo no fim de "loc"
    detail.forEach(erro => {
      const campo = Array.isArray(erro.loc) ? erro.loc[erro.loc.length - 1] : "";
      const alvo = ERRO_POR_CAMPO[campo];
      if(alvo) $(alvo[0]).textContent = alvo[1];
      else $("lgErr").textContent = "Confira os dados e tente de novo.";
    });
  } else {
    $("lgErr").textContent = typeof detail === "string" ? detail : "Algo deu errado. Tente de novo.";
  }
}

function setModoLogin(modo){
  auth.modo = modo;
  const criar = modo === "criar";
  setSeg($("segLogin"), modo);
  $("lgTitle").textContent = criar ? "Criar conta" : "Entrar";
  $("lgConfirm").textContent = criar ? "Criar conta" : "Entrar";
  $("lgNomeBox").hidden = !criar;
  $("lgSenha").autocomplete = criar ? "new-password" : "current-password";
  limparErrosLogin();
}

function abrirLogin(modo){
  $("lgForm").reset();
  setModoLogin(modo);
  $("login").showModal();
  $(modo === "criar" ? "lgNome" : "lgEmail").focus();
}

bindSeg($("segLogin"), setModoLogin);
$("lgCancel").onclick = () => $("login").close();
$("lgForm").addEventListener("submit", async e => {
  e.preventDefault();
  limparErrosLogin();
  const criar = auth.modo === "criar";
  const email = $("lgEmail").value.trim(), senha = $("lgSenha").value;
  const botao = $("lgConfirm");
  botao.disabled = true;
  try {
    if(criar){
      const conta = await api("POST", "/api/contas", { nome: $("lgNome").value.trim(), email, senha });
      if(!conta.ok){ mostrarErrosLogin(conta.dados); return; }
    }
    // Depois de criar a conta, já entra com os mesmos dados.
    const login = await api("POST", "/api/contas/login", { email, senha });
    if(!login.ok){ mostrarErrosLogin(login.dados); return; }
    guardarToken(login.dados.access_token);
    await carregarUsuario();
    $("login").close();
    if(auth.usuario) toast(`${criar ? "Conta criada! " : ""}Olá, ${primeiroNome(auth.usuario.nome)}!`);
  } catch {
    $("lgErr").textContent = "Não foi possível falar com o servidor. A API está rodando?";
  } finally {
    botao.disabled = false;
  }
});
