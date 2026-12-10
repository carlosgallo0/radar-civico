// Filtros da página: tudo já vem pronto no HTML; aqui só se esconde ou mostra.

const pegar = <T extends HTMLElement>(seletor: string, em: ParentNode = document) =>
  em.querySelector<T>(seletor)!;
const todos = <T extends HTMLElement>(seletor: string, em: ParentNode = document) =>
  Array.from(em.querySelectorAll<T>(seletor));

const normalizar = (texto: string) =>
  texto
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase();

const busca = pegar<HTMLInputElement>('#busca');
const fonte = pegar<HTMLSelectElement>('#fonte');
const periodo = pegar<HTMLSelectElement>('#periodo');
const simbolicos = pegar<HTMLInputElement>('#simbolicos');
const limpar = pegar<HTMLButtonElement>('#limpar');
const caixaDosTemas = pegar('#temas');
const botoesDeTipo = todos<HTMLButtonElement>('button[data-especie]');

const itens = todos<HTMLLIElement>('[data-item]').map((el) => ({
  el,
  texto: normalizar(el.textContent ?? ''),
  temas: (el.dataset.temas ?? '').split('|').filter(Boolean),
}));
type Entrada = (typeof itens)[number];

const listas = todos('[data-lista]').map((el) => {
  const passo = Number(el.dataset.mostrar);
  return { el, passo, limite: passo, itens: itens.filter((i) => el.contains(i.el)) };
});

let especie = '';
let tema = '';

function passa({ el, texto }: Entrada, termos: string[], desde: number): boolean {
  if (!termos.every((t) => texto.includes(t))) return false;
  if (el.dataset.item === 'lei') {
    if (especie && el.dataset.tipo !== especie) return false;
    return simbolicos.checked || !el.dataset.simbolico;
  }
  if (fonte.value && el.dataset.fonte !== fonte.value) return false;
  return Number(el.dataset.ms) >= desde;
}

function aplicar() {
  const termos = normalizar(busca.value).split(/\s+/).filter(Boolean);
  const desde = periodo.value ? Date.now() - Number(periodo.value) * 3_600_000 : 0;

  for (const lista of listas) {
    let visiveis = lista.itens.filter((i) => passa(i, termos, desde));
    if (lista.el.id === 'lista-leis') {
      desenharTemas(visiveis);
      if (tema) visiveis = visiveis.filter((i) => i.temas.includes(tema));
    }
    const mostrados = new Set(visiveis.slice(0, lista.limite));
    for (const i of lista.itens) i.el.hidden = !mostrados.has(i);
    pegar('[data-vazio]', lista.el).hidden = visiveis.length > 0;
    pegar('[data-mais]', lista.el).hidden = visiveis.length <= lista.limite;
    for (const c of todos(`[data-conta="${lista.el.id}"]`)) c.textContent = String(visiveis.length);
  }
  limpar.hidden = !(busca.value || fonte.value || periodo.value || tema);
}

/** As barras contam antes do filtro de tema, para dar para trocar de um tema para outro. */
function desenharTemas(leis: Entrada[]) {
  const contagem = new Map<string, number>();
  for (const lei of leis) for (const t of lei.temas) contagem.set(t, (contagem.get(t) ?? 0) + 1);

  const mais = [...contagem].sort((a, b) => b[1] - a[1]).slice(0, 8);
  if (tema && !mais.some(([t]) => t === tema)) mais.push([tema, contagem.get(tema) ?? 0]);
  const maior = Math.max(1, ...mais.map(([, n]) => n));

  // Reaproveita as barras que já existem: assim a largura desliza em vez de piscar.
  const antigas = new Map(todos('button', caixaDosTemas).map((b) => [b.dataset.tema, b]));
  const barras = mais.map(([nome, n]) => {
    const barra = antigas.get(nome) ?? novaBarra(nome);
    barra.setAttribute('aria-pressed', String(nome === tema));
    pegar('b', barra).textContent = String(n);
    requestAnimationFrame(() => barra.style.setProperty('--largura', `${(n / maior) * 100}%`));
    return barra;
  });
  caixaDosTemas.replaceChildren(...barras);
}

function novaBarra(nome: string): HTMLButtonElement {
  const barra = document.createElement('button');
  barra.type = 'button';
  barra.dataset.tema = nome;
  const rotulo = document.createElement('span');
  rotulo.textContent = nome;
  barra.append(rotulo, document.createElement('i'), document.createElement('b'));
  barra.addEventListener('click', () => {
    tema = tema === nome ? '' : nome;
    recomecar();
  });
  return barra;
}

const semMovimento = matchMedia('(prefers-reduced-motion: reduce)');

/** Muda o filtro: volta as listas ao tamanho inicial e troca o conteúdo com uma transição. */
function recomecar({ animar = true } = {}) {
  for (const lista of listas) lista.limite = lista.passo;
  if (animar && 'startViewTransition' in document && !semMovimento.matches) {
    document.startViewTransition(aplicar);
  } else {
    aplicar();
  }
}

for (const lista of listas) {
  pegar('[data-mais]', lista.el).addEventListener('click', () => {
    lista.limite += lista.passo * 2;
    aplicar();
  });
}
busca.addEventListener('input', () => recomecar({ animar: false }));
for (const campo of [fonte, periodo, simbolicos]) {
  campo.addEventListener('change', () => recomecar());
}
for (const botao of botoesDeTipo) {
  botao.addEventListener('click', () => {
    especie = botao.dataset.especie ?? '';
    for (const b of botoesDeTipo) b.setAttribute('aria-pressed', String(b === botao));
    recomecar();
  });
}
limpar.addEventListener('click', () => {
  busca.value = fonte.value = periodo.value = tema = '';
  recomecar();
  busca.focus();
});

aplicar();
