/* Clube: Monte a caixa, planos e checkout da assinatura (HU04 a HU06). */
const PLANS = {
  mensal: {nome: "Mensal", nota: "Cobrado todo mês", desc: "Sem fidelidade. Cancele quando quiser."},
  trimestral: {nome: "Trimestral", nota: "Cobrado a cada 3 meses", desc: "Renova a cada três caixas.", save: "Economize 11%"},
  anual: {nome: "Anual", nota: "Cobrado uma vez por ano", desc: "Doze caixas com frete grátis.", save: "Economize 22%"}
};
const ITEMS = {
  cao: [
    {cat: "Petiscos", n: "Ossinho de frango", d: "Petisco natural desidratado"},
    {cat: "Brinquedos", n: "Bolinha que quica torto", d: "Pra correr atrás no parque"},
    {cat: "Acessórios", n: "Mordedor cesta", d: "Corda trançada resistente"},
    {cat: "Higiene", n: "Colônia suave", d: "Cheirinho de grama cortada"}
  ],
  gato: [
    {cat: "Petiscos", n: "Snack de salmão", d: "Petisco crocante sem corante"},
    {cat: "Brinquedos", n: "Novelo com guizo", d: "Pra caçar no tapete"},
    {cat: "Acessórios", n: "Ratinho com catnip", d: "Recheado com erva-do-gato"},
    {cat: "Higiene", n: "Escovinha de silicone", d: "Ajuda a tirar o pelo solto"}
  ]
};

const state = {pet: "cao", porte: "pequeno", plano: "mensal", pag: "pix"};

/* preços do Clube: vêm da simulação da API (HU05), uma por plano para o pet e o porte escolhidos */
const simulacoes = {};
const chaveSimulacao = plano => `${state.pet}|${state.pet === "cao" ? state.porte : ""}|${plano}`;
const corpoSimulacao = (plano, cupom = null) =>
  ({ pet: state.pet, porte: state.pet === "cao" ? state.porte : null, plano, cupom: cupom || null });
const precoDaCaixa = plano => { const s = simulacoes[chaveSimulacao(plano)]; return s ? brl(Number(s.valor_por_caixa)) : "—"; };

async function atualizarPrecosDoClube(){
  await Promise.all(Object.keys(PLANS).map(async plano => {
    const chave = chaveSimulacao(plano);
    if(simulacoes[chave]) return;
    try {
      const r = await api("POST", "/api/assinaturas/simulacao", corpoSimulacao(plano));
      if(r.ok) simulacoes[chave] = r.dados;
    } catch {}
  }));
  renderBuilder();
}

function renderBuilder(){
  $("fieldPorte").hidden = state.pet !== "cao";
  $("bPrice").innerHTML = `${precoDaCaixa(state.plano)} <small>/mês</small>`;
  $("bNote").textContent = PLANS[state.plano].nota;
  setSeg($("segPlano"), state.plano);
  renderPlans(); renderMonth();
}

function renderPlans(){
  $("plansGrid").innerHTML = Object.entries(PLANS).map(([k, p]) => `
    <button type="button" class="plan" data-v="${k}" aria-pressed="${state.plano === k}">
      <div class="topo-plano"><h3>${p.nome}</h3>${p.save ? `<span class="save">${p.save}</span>` : ""}</div>
      <div class="pp">${precoDaCaixa(k)} <small>/mês</small></div>
      <div class="desc">${p.desc}</div>
      <div class="desc">${p.nota}</div>
    </button>`).join("");
}

function renderMonth(){
  $("caixaTitle").textContent = state.pet === "cao" ? "Na caixa deste mês, versão cão" : "Na caixa deste mês, versão gato";
  $("monthGrid").innerHTML = ITEMS[state.pet].map(i => `<li>${tile(i.cat, i.n)}<div><b>${i.n}</b><span>${i.d}</span></div></li>`).join("");
  // Os itens do mês saltando da caixa de papelão do "Monte a caixa".
  $("boxItems").innerHTML = ITEMS[state.pet].map(i => `<span class="em">${EMOJI_DO_ITEM[i.n] || "🎁"}</span>`).join("");
}

/* checkout da assinatura: totais e cupom pela simulação (HU05), confirmação pela API (HU06) */
let simulacaoDoCheckout = null, erroDoCupom = "", esperaDoCupom;

async function atualizarTotaisDoCheckout(){
  const cupom = $("ckCupom").value.trim();
  try {
    let r = await api("POST", "/api/assinaturas/simulacao", corpoSimulacao(state.plano, cupom));
    erroDoCupom = "";
    if(!r.ok && cupom){ // cupom inválido: mostra o aviso e o total sem ele
      erroDoCupom = mensagemDeErro(r, "Cupom inválido");
      r = await api("POST", "/api/assinaturas/simulacao", corpoSimulacao(state.plano));
    }
    simulacaoDoCheckout = r.ok ? r.dados : null;
  } catch { simulacaoDoCheckout = null; }
  renderTotals();
}

function renderTotals(){
  const h = $("cupomHint"), cupom = $("ckCupom").value.trim();
  if(!cupom){ h.textContent = ""; h.className = "hint"; }
  else if(erroDoCupom){ h.textContent = erroDoCupom; h.className = "hint err"; }
  else if(simulacaoDoCheckout && Number(simulacaoDoCheckout.desconto_cupom) > 0){ h.textContent = "10% off na primeira caixa"; h.className = "hint ok"; }
  const s = simulacaoDoCheckout;
  if(!s){ $("ckTotals").innerHTML = `<div><span>Calculando o total...</span></div>`; return; }
  const caixas = s.caixas_por_cobranca;
  $("ckTotals").innerHTML = `
    <div><span>${PLANS[state.plano].nome} (${caixas} ${caixas > 1 ? "caixas" : "caixa"})</span><span>${brl(Number(s.subtotal))}</span></div>
    <div><span>Frete</span><span>${Number(s.frete) === 0 ? "Grátis" : brl(Number(s.frete))}</span></div>
    ${Number(s.desconto_cupom) > 0 ? `<div><span>Cupom</span><span>− ${brl(Number(s.desconto_cupom))}</span></div>` : ""}
    <div class="grand"><span>Total agora</span><span>${brl(Number(s.total))}</span></div>`;
}

function openCheckout(){
  if(!auth.usuario){ abrirLogin("entrar"); toast("Entre na sua conta para assinar o Clube"); return; }
  const pet = state.pet === "cao" ? `cão de porte ${state.porte === "medio" ? "médio" : state.porte}` : "gato";
  $("ckRecap").textContent = `Caixa para ${pet}, plano ${PLANS[state.plano].nome.toLowerCase()}.`;
  if(!$("ckNome").value) $("ckNome").value = auth.usuario.nome;
  if(!$("ckEmail").value) $("ckEmail").value = auth.usuario.email;
  $("ckErr").textContent = "";
  simulacaoDoCheckout = null; renderTotals(); atualizarTotaisDoCheckout();
  $("checkout").showModal();
}

$("btnAssinar").onclick = openCheckout;
$("ckCancel").onclick = () => $("checkout").close();
$("ckCep").addEventListener("input", e => formatarCep(e.target, $("cepHint")));
$("ckCupom").addEventListener("input", () => {
  clearTimeout(esperaDoCupom);
  esperaDoCupom = setTimeout(atualizarTotaisDoCheckout, 300);
});
bindSeg($("segPag"), v => {
  state.pag = v;
  $("cardFields").hidden = v !== "cartao";
  $("pixBox").style.display = v === "pix" ? "block" : "none";
});
$("pixBox").style.display = "block";
$("ckCard").addEventListener("input", e => {
  e.target.value = e.target.value.replace(/\D/g, "").slice(0, 16).replace(/(\d{4})(?=\d)/g, "$1 ");
});

$("ckConfirm").onclick = async () => {
  const nome = $("ckNome").value.trim(), email = $("ckEmail").value.trim();
  const cep = $("ckCep").value.replace(/\D/g, ""), cartao = $("ckCard").value.replace(/\D/g, "");
  let err = "";
  if(!nome) err = "Preencha seu nome.";
  else if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) err = "Informe um e-mail válido.";
  else if(cep.length !== 8) err = "Informe um CEP com 8 dígitos.";
  else if(state.pag === "cartao" && cartao.length !== 16) err = "O número do cartão precisa ter 16 dígitos.";
  else if(erroDoCupom) err = "Corrija ou apague o cupom.";
  if(err){ $("ckErr").textContent = err; return; }
  const botao = $("ckConfirm");
  botao.disabled = true;
  try {
    const r = await api("POST", "/api/assinaturas", {
      ...corpoSimulacao(state.plano, $("ckCupom").value.trim()), nome, email, cep,
      pagamento: state.pag === "cartao" ? { forma: "cartao", numero_cartao: cartao } : { forma: "pix" }
    });
    if(r.ok){
      $("checkout").close();
      toast("Assinatura confirmada!");
      await carregarUsuario();
      irPara("conta");
    } else if(r.status === 401){ $("checkout").close(); sessaoExpirou(); }
    else $("ckErr").textContent = mensagemDeErro(r, "Confira os dados e tente de novo.");
  } catch {
    $("ckErr").textContent = "Não foi possível falar com o servidor.";
  } finally {
    botao.disabled = false;
  }
};

bindSeg($("segPet"), v => { state.pet = v; renderBuilder(); atualizarPrecosDoClube(); });
bindSeg($("segPorte"), v => { state.porte = v; renderBuilder(); atualizarPrecosDoClube(); });
bindSeg($("segPlano"), v => { state.plano = v; renderBuilder(); });
$("plansGrid").addEventListener("click", e => {
  const b = e.target.closest(".plan"); if(!b) return;
  state.plano = b.dataset.v; renderBuilder();
  $("montar").scrollIntoView();
});
