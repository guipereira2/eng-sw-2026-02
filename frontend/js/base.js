/* Utilidades usadas por todas as áreas: DOM, formatação, aviso flutuante, sessão e chamadas à API. */
const $ = id => document.getElementById(id);
const brl = v => v.toLocaleString("pt-BR", {style: "currency", currency: "BRL"});
const STAGES = ["Pago", "Separando", "Enviado", "Entregue"];

function esc(t){ return String(t).replace(/[&<>"']/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c])); }

let esperaDoToast;
function toast(msg){
  const t = $("toast");
  t.textContent = msg; t.classList.add("show");
  clearTimeout(esperaDoToast);
  esperaDoToast = setTimeout(() => t.classList.remove("show"), 2200);
}

function setSeg(el, v){
  el.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", b.dataset.v === v ? "true" : "false"));
}
function bindSeg(el, fn){
  el.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if(!b) return;
    setSeg(el, b.dataset.v); fn(b.dataset.v);
  });
}

function formatarCep(input, dica){
  let v = input.value.replace(/\D/g, "").slice(0, 8);
  if(v.length > 5) v = v.slice(0, 5) + "-" + v.slice(5);
  input.value = v;
  if(v.replace("-", "").length === 8){ dica.textContent = "Entrega em até 5 dias úteis"; dica.className = "hint ok"; }
  else { dica.textContent = v ? "CEP com 8 dígitos" : ""; dica.className = "hint"; }
}

const fmtData = d => d.toLocaleDateString("pt-BR", {day: "2-digit", month: "long"});
// new Date("2026-12-30") seria meia-noite UTC, que no Brasil vira o dia 29.
function dataDaApi(texto){ const [a, m, d] = texto.split("-").map(Number); return new Date(a, m - 1, d); }
const dataEHora = iso => new Date(iso).toLocaleString("pt-BR", {day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit"});
const primeiroNome = nome => String(nome).trim().split(/\s+/)[0];

/* sessão (HU01 e HU02) */
const TOKEN_KEY = "ciclobox.token";
const auth = { usuario: null, modo: "entrar" };
let tokenEmMemoria = null; // vale quando o navegador bloqueia o localStorage

function lerToken(){ try { return localStorage.getItem(TOKEN_KEY) ?? tokenEmMemoria; } catch { return tokenEmMemoria; } }
function guardarToken(t){ tokenEmMemoria = t; try { localStorage.setItem(TOKEN_KEY, t); } catch {} }
function apagarToken(){ tokenEmMemoria = null; try { localStorage.removeItem(TOKEN_KEY); } catch {} }

async function api(metodo, caminho, corpo){
  const headers = {};
  const token = lerToken();
  if(token) headers.Authorization = `Bearer ${token}`;
  if(corpo !== undefined) headers["Content-Type"] = "application/json";
  const r = await fetch(caminho, { method: metodo, headers, body: corpo === undefined ? undefined : JSON.stringify(corpo) });
  const dados = await r.json().catch(() => null);
  return { ok: r.ok, status: r.status, dados };
}

const mensagemDeErro = (r, padrao) => typeof r.dados?.detail === "string" ? r.dados.detail : padrao;

function sessaoExpirou(){
  apagarToken(); auth.usuario = null; renderContaTopo();
  toast("Sua sessão expirou. Entre de novo.");
}

/* tema claro ou escuro: começa pelo do sistema; o botão da navbar troca e guarda a escolha */
const ICONE_SOL = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>`;
const ICONE_LUA = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>`;
const temaDoSistema = () => window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
const temaAtual = () => document.documentElement.dataset.theme || temaDoSistema();

function renderBotaoDoTema(){
  const escuro = temaAtual() === "dark";
  $("temaBtn").innerHTML = escuro ? ICONE_SOL : ICONE_LUA;
  $("temaBtn").setAttribute("aria-label", escuro ? "Usar tema claro" : "Usar tema escuro");
}
$("temaBtn").addEventListener("click", () => {
  const novo = temaAtual() === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = novo;
  try { localStorage.setItem("ciclobox.tema", novo); } catch {}
  renderBotaoDoTema();
});
