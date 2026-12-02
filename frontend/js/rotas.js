/* Páginas pelo endereço (#/loja, #/clube, #/conta). Tudo fica no mesmo documento, então o carrinho e a sessão continuam ao trocar de página. */
const PAGINAS = {inicio: "Início", loja: "Loja", clube: "Clube", conta: "Minha conta"};

const paginaAtual = () => { const p = (location.hash.match(/^#\/(\w+)/) || [])[1]; return p in PAGINAS ? p : "inicio"; };

function mostrarPagina(){
  const pagina = paginaAtual();
  document.querySelectorAll("[data-pagina]").forEach(el => { el.hidden = el.dataset.pagina !== pagina; });
  document.querySelectorAll("[data-link]").forEach(a => {
    if(a.dataset.link === pagina) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  document.title = pagina === "inicio" ? "Ciclo Box Pet (demo)" : `${PAGINAS[pagina]} · Ciclo Box Pet (demo)`;
  window.scrollTo(0, 0);
}

const irPara = pagina => { location.hash = pagina === "inicio" ? "#/" : `#/${pagina}`; };

window.addEventListener("hashchange", mostrarPagina);
