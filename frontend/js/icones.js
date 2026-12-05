/* Ícones: o emoji do item quando houver; senão, a silhueta da categoria. Os dois sobre um fundo suave na cor da categoria. */
const COR_DA_CATEGORIA = {"Alimentação": "c-am", "Petiscos": "c-vm", "Brinquedos": "c-az", "Higiene": "c-az", "Acessórios": "c-vm"};

const DESENHO_DA_CATEGORIA = {
  // tigela com ração
  "Alimentação": `<path d="M3 12h18a9 8 0 0 1-18 0Z"/><rect x="2" y="10.5" width="20" height="2" rx="1"/><circle cx="9" cy="8.6" r="1.6"/><circle cx="12.5" cy="7.6" r="1.6"/><circle cx="15.6" cy="8.8" r="1.5"/>`,
  // osso
  "Petiscos": `<g transform="rotate(-35 12 12)"><rect x="5.5" y="10.4" width="13" height="3.2"/><circle cx="5.4" cy="10.1" r="2.4"/><circle cx="5.4" cy="13.9" r="2.4"/><circle cx="18.6" cy="10.1" r="2.4"/><circle cx="18.6" cy="13.9" r="2.4"/></g>`,
  // bola de tênis
  "Brinquedos": `<circle cx="12" cy="12" r="9"/><path class="vazado" d="M5.6 5.8c3.4 3 3.4 9.4 0 12.4M18.4 5.8c-3.4 3-3.4 9.4 0 12.4"/>`,
  // frasco de shampoo
  "Higiene": `<rect x="7" y="9" width="10" height="13" rx="2.5"/><rect x="10" y="5.5" width="4" height="4"/><rect x="9" y="3" width="8" height="2.5" rx="1"/><path class="vazado" d="M10 15h4"/>`,
  // pata
  "Acessórios": `<ellipse cx="12" cy="16" rx="4.6" ry="3.9"/><circle cx="6.3" cy="10.6" r="2"/><circle cx="9.8" cy="6.9" r="2.1"/><circle cx="14.2" cy="6.9" r="2.1"/><circle cx="17.7" cy="10.6" r="2"/>`
};

// Emoji de cada item, pelo nome: produtos da loja (seed da migration de produtos) e itens da caixa do Clube.
// Item sem emoji aqui usa o desenho da categoria.
const EMOJI_DO_ITEM = {
  "Ração cães adultos 10 kg": "🐶", "Ração gatos castrados 3 kg": "🐱",
  "Areia sanitária 4 kg": "🪣", "Tapete higiênico 30 un.": "🧻",
  "Ossinho de frango 200 g": "🦴", "Bifinho de carne 500 g": "🥩", "Snack de salmão 80 g": "🐟",
  "Kit com 3 bolinhas": "🥎", "Ratinho com catnip": "🐭", "Varinha de penas": "🪶",
  "Shampoo neutro 500 ml": "🧴", "Escova de silicone": "🪮",
  "Comedouro de inox": "🥣", "Guia retrátil 5 m": "🦮", "Arranhador de papelão": "📦", "Caminha redonda": "🛏️",
  "Ossinho de frango": "🦴", "Bolinha que quica torto": "🥎", "Mordedor cesta": "🪢", "Colônia suave": "🌿",
  "Snack de salmão": "🐟", "Novelo com guizo": "🧶", "Escovinha de silicone": "🪮"
};

function tile(categoria, nome){
  const emoji = EMOJI_DO_ITEM[nome];
  const desenho = DESENHO_DA_CATEGORIA[categoria] || DESENHO_DA_CATEGORIA["Acessórios"];
  const conteudo = emoji
    ? `<span class="emoji" aria-hidden="true">${emoji}</span>`
    : `<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">${desenho}</svg>`;
  return `<span class="tile ${COR_DA_CATEGORIA[categoria] || "c-az"}">${conteudo}</span>`;
}

function preencherIcones(raiz = document){
  raiz.querySelectorAll("[data-icone]").forEach(el => { el.outerHTML = tile(el.dataset.icone); });
}
