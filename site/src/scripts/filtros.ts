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
const quandoIr = pegar<HTMLSelectElement>('#dia');
const casa = pegar<HTMLSelectElement>('#casa');
const gratis = pegar<HTMLInputElement>('#gratis');
const botoesDeCategoria = todos<HTMLButtonElement>('[data-categoria-botao]');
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
let categoria = '';

/** "2026-12-11", no fuso de Brasília. Comparar esses textos é comparar datas. */
const diaDe = (quando: Date) => quando.toLocaleDateString('sv-SE', { timeZone: 'America/Sao_Paulo' });
const daquiA = (dias: number) => diaDe(new Date(Date.now() + dias * 86_400_000));

/** Primeiro e último dia escolhidos na agenda. */
function intervalo(): [string, string] {
  const hoje = diaDe(new Date());
  if (quandoIr.value === 'hoje') return [hoje, hoje];
  if (quandoIr.value === '7') return [hoje, daquiA(6)];
  if (quandoIr.value === 'fds') {
    // De sexta a domingo; se já é fim de semana, do dia de hoje em diante.
    const semana = new Date(`${hoje}T12:00:00Z`).getUTCDay();
    const domingo = (7 - semana) % 7;
    return [daquiA(Math.max(0, domingo - 2)), daquiA(domingo)];
  }
  return [hoje, '9999'];
}

function passa({ el, texto }: Entrada, termos: string[], desde: number): boolean {
  if (!termos.every((t) => texto.includes(t))) return false;
  if (el.dataset.item === 'lei') {
    if (especie && el.dataset.tipo !== especie) return false;
    return simbolicos.checked || !el.dataset.simbolico;
  }
  if (el.dataset.item === 'filme') {
    if ((categoria && categoria !== 'cinema') || gratis.checked) return false;
    if (casa.value && !el.dataset.casas!.split('|').includes(casa.value)) return false;
    return el.dataset.estreia! <= intervalo()[1];
  }
  if (el.dataset.item === 'evento') {
    if (categoria && el.dataset.categoria !== categoria) return false;
    if (casa.value && el.dataset.casa !== casa.value) return false;
    if (gratis.checked && !el.dataset.gratis) return false;
    const [de, ate] = intervalo();
    // Sem data conhecida, só aparece quando não se escolhe um dia.
    if (!el.dataset.fim) return !quandoIr.value;
    return el.dataset.fim >= de && el.dataset.inicio! <= ate;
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
  // Sem nada para mostrar, o bloco inteiro sai de cena, com o título.
  for (const bloco of todos('[data-some-vazio]')) {
    bloco.hidden = !bloco.querySelector('[data-item]:not([hidden])');
  }
  limpar.hidden = !(
    busca.value || fonte.value || periodo.value || tema ||
    categoria || quandoIr.value || casa.value || gratis.checked
  );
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
    // Outro clique no meio da animação cancela a anterior; não é erro.
    document.startViewTransition(aplicar).ready.catch(() => {});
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
for (const campo of [fonte, periodo, simbolicos, quandoIr, casa, gratis]) {
  campo.addEventListener('change', () => recomecar());
}
for (const botao of botoesDeTipo) {
  botao.addEventListener('click', () => {
    especie = botao.dataset.especie ?? '';
    for (const b of botoesDeTipo) b.setAttribute('aria-pressed', String(b === botao));
    recomecar();
  });
}
function escolherCategoria(escolhida: string) {
  categoria = escolhida;
  for (const b of botoesDeCategoria) {
    b.setAttribute('aria-pressed', String(b.dataset.categoriaBotao === escolhida));
  }
}
for (const botao of botoesDeCategoria) {
  botao.addEventListener('click', () => {
    escolherCategoria(botao.dataset.categoriaBotao ?? '');
    recomecar();
  });
}
limpar.addEventListener('click', () => {
  busca.value = fonte.value = periodo.value = tema = quandoIr.value = casa.value = '';
  gratis.checked = false;
  escolherCategoria('');
  recomecar();
  busca.focus();
});

aplicar();
