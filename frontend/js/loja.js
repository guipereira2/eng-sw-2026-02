/* Loja: produtos (HU03), carrinho e compra programada (HU12, HU13 e HU16) e pedidos (HU14 e HU15). */
const PET_LABEL = {cao: "Cão", gato: "Gato", ambos: "Cão e gato"};
const FORMA_DE_PAGAMENTO = {"Pix": "pix", "Cartão de crédito": "cartao", "Boleto": "boleto"};
const FREQUENCIAS = [[0, "Compra única"], [30, "A cada 30 dias (5% off)"], [45, "A cada 45 dias (5% off)"], [60, "A cada 60 dias (5% off)"]];

const produtos = new Map(); // id -> produto da API, inclusive os que saíram do filtro e estão no carrinho
const loja = {pet: "todos", cat: "todas", estado: "carregando", ids: [], consulta: 0};
const cart = {};
const cartFreq = {};
let totaisDoCarrinho = null, consultaDosTotais = 0;
const pedidos = { estado: "deslogado", lista: [] };

async function carregarProdutos(){
  const consulta = ++loja.consulta;
  loja.estado = "carregando"; renderStore();
  const params = new URLSearchParams();
  if(loja.pet !== "todos") params.set("pet", loja.pet);
  if(loja.cat !== "todas") params.set("categoria", loja.cat);
  try {
    const r = await api("GET", `/api/produtos${params.toString() ? "?" + params : ""}`);
    if(consulta !== loja.consulta) return; // chegou depois de outro filtro
    if(r.ok){ r.dados.forEach(p => produtos.set(p.id, p)); loja.ids = r.dados.map(p => p.id); loja.estado = "ok"; }
    else loja.estado = "erro";
  } catch { if(consulta === loja.consulta) loja.estado = "erro"; }
  renderStore();
}

function renderStore(){
  const aviso = texto => `<div class="store-empty">${texto}</div>`;
  if(loja.estado === "carregando"){ $("prodGrid").innerHTML = aviso("Carregando produtos..."); return; }
  if(loja.estado === "erro"){ $("prodGrid").innerHTML = aviso("Não foi possível carregar os produtos. Tente recarregar a página."); return; }
  if(!loja.ids.length){ $("prodGrid").innerHTML = aviso("Nenhum produto com esses filtros. Tente outra categoria."); return; }
  $("prodGrid").innerHTML = loja.ids.map(id => cartaoDoProduto(produtos.get(id))).join("");
}

const cartaoDoProduto = p => `
    <div class="prod">
      ${tile(p.categoria, p.nome)}
      <div class="corpo">
        <div class="meta">${esc(p.categoria)} · ${PET_LABEL[p.pet]}</div>
        <h3>${esc(p.nome)}</h3>
        ${p.aceita_programada ? `<div class="progtag">Aceita compra programada</div>` : ""}
        <div class="bottom">
          <span class="pr">${brl(Number(p.preco))}</span>
          <button class="btn btn-primary btn-sm" type="button" data-add="${p.id}">Adicionar</button>
        </div>
      </div>
    </div>`;

// Início: uma amostra fixa da loja, carregada uma vez.
async function carregarDestaques(){
  try {
    const r = await api("GET", "/api/produtos");
    if(!r.ok) return;
    r.dados.forEach(p => produtos.set(p.id, p));
    const escolhidos = ["Alimentação", "Petiscos", "Brinquedos", "Acessórios"]
      .map(cat => r.dados.find(p => p.categoria === cat)).filter(Boolean);
    $("destaques").innerHTML = escolhidos.map(cartaoDoProduto).join("");
  } catch {}
}

function updateCartBtn(){
  const qtd = Object.values(cart).reduce((a, b) => a + b, 0);
  $("cartCount").textContent = qtd; $("cartCount").dataset.qtd = qtd;
}
const itensDoCarrinho = () => Object.keys(cart).map(id =>
  ({ produto_id: Number(id), quantidade: cart[id], frequencia_dias: cartFreq[id] || null }));

async function atualizarTotaisDoCarrinho(){
  const consulta = ++consultaDosTotais;
  if(!Object.keys(cart).length){ totaisDoCarrinho = null; renderCart(); return; }
  try {
    const r = await api("POST", "/api/carrinho/totais", { itens: itensDoCarrinho() });
    if(consulta !== consultaDosTotais) return; // o carrinho mudou de novo
    totaisDoCarrinho = r.ok ? r.dados : { erro: mensagemDeErro(r, "Não foi possível calcular o total.") };
  } catch { if(consulta === consultaDosTotais) totaisDoCarrinho = { erro: "Não foi possível falar com o servidor." }; }
  renderCart();
}

function freqSelect(id){
  const f = cartFreq[id] || 0;
  return `<select class="freq" data-freq="${id}" aria-label="Frequência de entrega">${FREQUENCIAS.map(([v, l]) => `<option value="${v}" ${v === f ? "selected" : ""}>${l}</option>`).join("")}</select>`;
}

function renderCart(){
  const ids = Object.keys(cart);
  $("cartRest").hidden = !ids.length;
  $("cFinish").disabled = !ids.length;
  if(!ids.length){
    $("cartLines").innerHTML = `<p class="recap">Seu carrinho está vazio. Adicione produtos na loja.</p>`;
    return;
  }
  $("cartLines").innerHTML = ids.map(id => {
    const p = produtos.get(Number(id)), q = cart[id];
    return `<div class="cline">
      ${tile(p.categoria, p.nome)}
      <div><div class="nm">${esc(p.nome)}</div><div class="sm">${brl(Number(p.preco))} cada · <button class="linkbtn" type="button" data-act="rm" data-id="${id}">Remover</button></div>${p.aceita_programada ? freqSelect(id) : ""}</div>
      <div class="qty"><button type="button" data-act="dec" data-id="${id}" aria-label="Diminuir">−</button>${q}<button type="button" data-act="inc" data-id="${id}" aria-label="Aumentar">+</button></div>
    </div>`;
  }).join("");
  const t = totaisDoCarrinho;
  if(!t){ $("cTotals").innerHTML = `<div><span>Calculando o total...</span></div>`; return; }
  if(t.erro){ $("cTotals").innerHTML = `<div><span>${esc(t.erro)}</span></div>`; return; }
  const menos = v => Number(v) > 0;
  $("cTotals").innerHTML = `
    <div><span>Subtotal</span><span>${brl(Number(t.subtotal))}</span></div>
    ${menos(t.desconto_programada) ? `<div><span>Compra programada (5%)</span><span>− ${brl(Number(t.desconto_programada))}</span></div>` : ""}
    ${menos(t.desconto_membro) ? `<div><span>Desconto do Clube (10%)</span><span>− ${brl(Number(t.desconto_membro))}</span></div>` : ""}
    <div><span>Frete</span><span>${Number(t.frete) === 0 ? "Grátis" : brl(Number(t.frete))}</span></div>
    <div class="grand"><span>Total</span><span>${brl(Number(t.total))}</span></div>`;
}
function mudouCarrinho(){ updateCartBtn(); renderCart(); atualizarTotaisDoCarrinho(); }
function openCart(){ $("cErr").textContent = ""; renderCart(); atualizarTotaisDoCarrinho(); $("cart").showModal(); }

async function carregarPedidos(){
  if(!auth.usuario){ pedidos.estado = "deslogado"; pedidos.lista = []; renderOrders(); return; }
  try {
    const r = await api("GET", "/api/pedidos");
    pedidos.estado = r.ok ? "ok" : "erro";
    pedidos.lista = r.ok ? r.dados : [];
  } catch { pedidos.estado = "erro"; pedidos.lista = []; }
  renderOrders();
}

const linhaDoTempo = etapa => `<ol class="tl">${STAGES.map((st, i) => `<li class="${i <= etapa ? "done" : ""}">${st}</li>`).join("")}</ol>`;

function renderOrders(){
  const el = $("orders");
  const aviso = texto => `<p class="aviso">${texto}</p>`;
  if(pedidos.estado === "deslogado"){ el.innerHTML = aviso("Entre na sua conta para ver seus pedidos."); return; }
  if(pedidos.estado === "erro"){ el.innerHTML = aviso("Não foi possível carregar seus pedidos. Tente recarregar a página."); return; }
  if(!pedidos.lista.length){ el.innerHTML = aviso("Nenhum pedido avulso ainda. Os pedidos feitos na loja aparecem aqui."); return; }
  el.innerHTML = pedidos.lista.map(o => {
    const etapa = STAGES.indexOf(o.status);
    return `<div class="order">
      <div class="ohead"><span>Pedido #${o.id}</span><span>${brl(Number(o.total))}</span></div>
      <div class="oitems">${o.itens.map(i => `${i.quantidade}× ${esc(i.nome)}${i.frequencia_dias ? " (programada)" : ""}`).join(", ")}. Feito em ${new Date(o.criado_em).toLocaleDateString("pt-BR")}.</div>
      ${linhaDoTempo(etapa)}
      <button class="btn btn-sm" type="button" data-adv="${o.id}" ${etapa >= STAGES.length - 1 ? "disabled" : ""}>Avançar status do pedido</button>
    </div>`;
  }).join("");
}

function adicionarAoCarrinho(e){
  const b = e.target.closest("[data-add]"); if(!b) return;
  cart[b.dataset.add] = (cart[b.dataset.add] || 0) + 1;
  updateCartBtn(); toast(`${produtos.get(Number(b.dataset.add)).nome} adicionado ao carrinho`);
}
$("prodGrid").addEventListener("click", adicionarAoCarrinho);
$("destaques").addEventListener("click", adicionarAoCarrinho);
$("cartLines").addEventListener("click", e => {
  const b = e.target.closest("[data-act]"); if(!b) return;
  const id = b.dataset.id;
  if(b.dataset.act === "inc") cart[id]++;
  if(b.dataset.act === "dec") cart[id]--;
  if(b.dataset.act === "rm" || cart[id] <= 0){ delete cart[id]; delete cartFreq[id]; }
  mudouCarrinho();
});
$("cartLines").addEventListener("change", e => {
  const s = e.target.closest("[data-freq]"); if(!s) return;
  const v = +s.value;
  if(v) cartFreq[s.dataset.freq] = v; else delete cartFreq[s.dataset.freq];
  renderCart(); atualizarTotaisDoCarrinho();
});
$("cCep").addEventListener("input", e => formatarCep(e.target, $("cCepHint")));
$("cartBtn").onclick = openCart;
$("cClose").onclick = () => $("cart").close();
$("cFinish").onclick = async () => {
  if(!Object.keys(cart).length) return;
  if(!auth.usuario){ $("cart").close(); abrirLogin("entrar"); toast("Entre na sua conta para finalizar a compra"); return; }
  const cep = $("cCep").value.replace(/\D/g, "");
  if(cep.length !== 8){ $("cErr").textContent = "Informe um CEP com 8 dígitos para a entrega."; return; }
  const botao = $("cFinish");
  botao.disabled = true;
  try {
    const r = await api("POST", "/api/pedidos", { itens: itensDoCarrinho(), cep, forma_pagamento: FORMA_DE_PAGAMENTO[$("cPag").value] });
    if(r.ok){
      Object.keys(cart).forEach(id => { delete cart[id]; delete cartFreq[id]; });
      updateCartBtn();
      $("cart").close();
      toast(`Pedido #${r.dados.id} confirmado!`);
      carregarPedidos();
      carregarProgramadas();
      irPara("conta");
    } else if(r.status === 401){ $("cart").close(); sessaoExpirou(); }
    else $("cErr").textContent = mensagemDeErro(r, "Confira o carrinho e tente de novo.");
  } catch {
    $("cErr").textContent = "Não foi possível falar com o servidor.";
  } finally {
    botao.disabled = !Object.keys(cart).length;
  }
};
$("orders").addEventListener("click", async e => {
  const b = e.target.closest("[data-adv]"); if(!b) return;
  b.disabled = true;
  try {
    const r = await api("POST", `/api/pedidos/${b.dataset.adv}/avancar-status`);
    if(r.ok) toast(`Pedido #${r.dados.id}: ${r.dados.status.toLowerCase()}`);
    else toast(mensagemDeErro(r, "Não foi possível avançar o pedido."));
  } catch { toast("Não foi possível falar com o servidor."); }
  carregarPedidos();
});
bindSeg($("fPet"), v => { loja.pet = v; carregarProdutos(); });
bindSeg($("fCat"), v => { loja.cat = v; carregarProdutos(); });
$("heroCats").addEventListener("click", e => {
  const b = e.target.closest("[data-cat]"); if(!b) return;
  loja.cat = b.dataset.cat; setSeg($("fCat"), loja.cat); carregarProdutos();
  irPara("loja");
});
