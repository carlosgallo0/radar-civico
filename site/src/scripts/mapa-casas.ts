// O mapa das casas (gaveta Onde), do lado da página: o balão, o painel da casa escolhida, a conta
// em cima do mapa e o realce entre o mapa, a lista e as regiões. As contas vêm de filtros.ts, que
// pinta o mapa (data-passa e data-hoje em cada casa; data-acesas e data-hoje no mapa); o clique de
// cada casa é o mesmo dos botões da lista, o "Só em…".
import { textoDaAgenda } from '../lib/mapaCasas';
import { pegar, todos } from './dom';
import { aoFiltrar, casaDoMapa, programasDaCasa, tirarCasa } from './filtros';

const figura = document.querySelector<HTMLElement>('.mapa-casas');
const quadro = document.querySelector<HTMLElement>('.mapa-quadro');
const balao = document.querySelector<HTMLElement>('#mapa-balao');
const painel = document.querySelector<HTMLElement>('#casa-painel');
const svg = figura?.querySelector('svg');

const toque = matchMedia('(pointer: coarse)');
/** Distância entre o balão e a casa, em px. */
const FOLGA = 8;
/** Quantos programas o painel lista; o resto, na agenda. */
const NO_PAINEL = 5;

const marcas = todos<HTMLElement>('.mapa-casas .casa');
const marcaDe = new Map(marcas.map((m) => [m.dataset.casa!, m]));
/** Os botões da lista ao lado do mapa, pelo nome da casa. */
const naLista = new Map(
  todos<HTMLElement>('.onde .casas-lista [data-casa-botao]').map((b) => [b.dataset.casaBotao!, b]),
);

function acao(casa: HTMLElement) {
  const verbo = toque.matches ? 'Toque' : 'Clique';
  if (casa.dataset.n === '0') return `${verbo} para abrir o site ↗`;
  return casa.getAttribute('aria-pressed') === 'true'
    ? `${verbo} de novo para tirar`
    : `${verbo} para ver a agenda dela`;
}

// O balão ---------------------------------------------------------------------------------------

function mostrar(casa: HTMLElement) {
  if (!quadro || !balao) return;
  const d = casa.dataset;
  const n = Number(d.n);
  pegar('strong', balao).textContent = d.casa ?? '';
  pegar('[data-balao="bairro"]', balao).textContent = d.bairro ?? '';
  pegar('[data-balao="agenda"]', balao).textContent = textoDaAgenda(n, Number(d.passa ?? n), Number(d.hoje ?? 0));
  pegar('small', balao).textContent = [d.grupo, acao(casa)].filter(Boolean).join(' · ');
  balao.hidden = false;
  // Tudo na escala da página (offset* e client*), que no computador vai a 80%.
  const largura = quadro.clientWidth;
  const altura = quadro.clientHeight;
  const x = (parseFloat(d.x!) / 100) * largura;
  const y = (parseFloat(d.y!) / 100) * altura;
  const r = (parseFloat(d.r!) / 100) * altura;
  const { offsetWidth: w, offsetHeight: h } = balao;
  // Em cima da casa; sem espaço no alto, embaixo. Nunca para fora do quadro dos lados.
  const acima = y - r - FOLGA - h;
  balao.style.top = `${acima >= 0 ? acima : y + r + FOLGA}px`;
  balao.style.left = `${Math.min(Math.max(x - w / 2, 0), largura - w)}px`;
}

function esconder() {
  if (balao) balao.hidden = true;
}

/** A casa em destaque no mapa e na lista, ao mesmo tempo. */
function realcar(nome: string, sim: boolean) {
  marcaDe.get(nome)?.classList.toggle('realce', sim);
  naLista.get(nome)?.classList.toggle('realce', sim);
}

for (const casa of marcas) {
  const nome = casa.dataset.casa!;
  const entrar = () => {
    mostrar(casa);
    realcar(nome, true);
  };
  const sair = () => {
    esconder();
    realcar(nome, false);
  };
  casa.addEventListener('pointerenter', entrar);
  casa.addEventListener('pointerleave', sair);
  casa.addEventListener('focus', entrar);
  casa.addEventListener('blur', sair);
  // O clique muda o "Só em…": o balão diz o que o próximo clique faz.
  casa.addEventListener('click', () => {
    if (!balao?.hidden) requestAnimationFrame(() => mostrar(casa));
  });
  // Um <g> com role="button" não ganha o Enter e o espaço sozinho, como um <button>.
  if (casa.dataset.casaBotao !== undefined) {
    casa.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      e.preventDefault();
      casa.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    });
  }
}

// Passar pela lista acende a casa no mapa, com o balão.
for (const [nome, botao] of naLista) {
  const casa = marcaDe.get(nome);
  if (!casa) continue;
  botao.addEventListener('pointerenter', () => {
    realcar(nome, true);
    mostrar(casa);
  });
  botao.addEventListener('pointerleave', () => {
    realcar(nome, false);
    esconder();
  });
}

// Passar por uma região (o botão ou o nome no mapa) apaga as outras um instante.
for (const botao of todos<HTMLElement>('.mapa-casas [data-regiao-botao]')) {
  const regiao = botao.dataset.regiaoBotao!;
  botao.addEventListener('pointerenter', () => {
    svg?.classList.add('realce-regiao');
    for (const m of marcas) m.classList.toggle('na-regiao', m.dataset.regional === regiao);
  });
  botao.addEventListener('pointerleave', () => svg?.classList.remove('realce-regiao'));
}

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') esconder();
});
// Com a tela de outro tamanho, a posição do balão já não vale.
addEventListener('resize', esconder);

// A conta em cima do mapa -------------------------------------------------------------------------

function contar() {
  const conta = figura?.querySelector('[data-mapa-conta]');
  if (!figura || !conta) return;
  const { acesas = '0', total = '0', hoje = '0', filtrado } = figura.dataset;
  const casas = `${total} ${total === '1' ? 'casa' : 'casas'}`;
  const comHoje = Number(hoje) > 0 ? ` · <b>${hoje}</b> com programa hoje` : '';
  conta.innerHTML =
    filtrado === 'true' || acesas !== total
      ? `<b>${acesas}</b> de ${casas} com programa nestes filtros${comHoje}`
      : `<b>${casas}</b> no mapa${comHoje}`;
}

// O painel da casa escolhida ----------------------------------------------------------------------

const SEMANA = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
const hojeISO = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const ddmm = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
const semana = (iso: string) => SEMANA[new Date(`${iso}T12:00:00`).getDay()];
const hora = (h: string | undefined) =>
  h ? ` · ${h.replace(/^0/, '').replace(':', 'h').replace(/h00$/, 'h')}` : '';

/** Quando é o programa, curto: "hoje · 19h", "sex 02/01 · 21h", "até 15/02". */
function quando(d: DOMStringMap, hoje: string) {
  if (d.inicio && d.inicio === hoje) return `hoje${hora(d.hora)}`;
  if (d.inicio && d.inicio > hoje) return `${semana(d.inicio)} ${ddmm(d.inicio)}${hora(d.hora)}`;
  if (d.fim && d.fim !== hoje) return `até ${ddmm(d.fim)}`;
  return d.fim ? 'último dia' : 'em cartaz';
}
/** Primeiro o que tem dia, na ordem dos dias e das horas; o que está em cartaz, no fim do dia. */
const ordem = (d: DOMStringMap, hoje: string) =>
  `${d.inicio && d.inicio > hoje ? d.inicio : hoje} ${d.inicio ? '0' : '1'} ${d.hora ?? '99'}`;

function abrirPainel(nome: string) {
  if (!painel) return;
  const casa = marcaDe.get(nome);
  const botao = naLista.get(nome);
  const d = casa?.dataset ?? {};
  const hoje = hojeISO();
  const programas = [...programasDaCasa(nome)].sort((a, b) =>
    ordem(a.dataset, hoje).localeCompare(ordem(b.dataset, hoje)),
  );
  const campo = (qual: string) => pegar(`[data-painel="${qual}"]`, painel);
  campo('grupo').textContent = d.grupo ?? botao?.closest('li')?.querySelector('small')?.firstChild?.textContent ?? '';
  campo('nome').textContent = nome;
  campo('bairro').textContent = d.bairro ?? '';
  const endereco = campo('endereco') as HTMLAnchorElement;
  endereco.hidden = !d.endereco;
  if (d.endereco) {
    endereco.textContent = `${d.endereco} ↗`;
    endereco.href = `https://www.openstreetmap.org/search?query=${encodeURIComponent(`${d.endereco}, Belo Horizonte`)}`;
  }
  const n = Number(d.n ?? programas.length);
  campo('conta').textContent = programas.length
    ? textoDaAgenda(Math.max(n, programas.length), programas.length, Number(d.hoje ?? 0))
    : 'Nada com os filtros de agora. Tire algum filtro para ver o resto.';
  campo('programas').replaceChildren(
    ...programas.slice(0, NO_PAINEL).map((el) => {
      const li = document.createElement('li');
      const data = document.createElement('span');
      data.className = 'quando';
      data.textContent = quando(el.dataset, hoje);
      data.classList.toggle('hoje', el.dataset.inicio === hoje);
      const titulo = el.querySelector<HTMLAnchorElement>(':scope > div:not(.bilhete) > a');
      const link = document.createElement('a');
      link.href = titulo?.href ?? '#';
      link.target = '_blank';
      link.rel = 'noopener';
      link.textContent = titulo?.textContent?.trim() ?? '';
      li.append(data, link);
      if (el.dataset.gratis) {
        const gratis = document.createElement('span');
        gratis.className = 'gratis';
        gratis.textContent = 'Grátis';
        li.append(gratis);
      }
      return li;
    }),
  );
  const agenda = pegar<HTMLButtonElement>('[data-painel-agenda]', painel);
  agenda.hidden = programas.length === 0;
  agenda.textContent = programas.length > NO_PAINEL ? `Ver os ${programas.length} na agenda ↓` : 'Ver na agenda ↓';
  const url = campo('url') as HTMLAnchorElement;
  const site = d.url ?? botao?.closest('li')?.querySelector<HTMLAnchorElement>('small a')?.href;
  url.hidden = !site;
  if (site) url.href = site;
  painel.hidden = false;
}

// Um clique em Onde filtra a agenda, que fica acima e muda de altura: a gaveta não pode sair do
// lugar debaixo do dedo. Guarda-se onde ela estava antes do clique e volta-se para lá depois.
const onde = figura?.closest<HTMLElement>('.onde');
let antes: number | null = null;
onde?.addEventListener(
  'click',
  () => {
    antes = onde.getBoundingClientRect().top;
    // O clique que não filtra (abrir um link, descer até a agenda) não deixa a conta para depois.
    setTimeout(() => (antes = null));
  },
  { capture: true },
);

let aberto = '';
function atualizar() {
  if (onde && antes !== null) {
    scrollBy({ top: onde.getBoundingClientRect().top - antes, behavior: 'instant' });
    antes = null;
  }
  contar();
  const nome = casaDoMapa();
  if (painel && !nome) painel.hidden = true;
  if (nome) abrirPainel(nome);
  // No celular o painel fica embaixo do mapa: quem acabou de tocar numa casa desce até ele.
  if (nome && nome !== aberto && painel && toque.matches && document.activeElement?.closest('.mapa-casas')) {
    painel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  aberto = nome;
}
aoFiltrar.push(atualizar);
atualizar();

painel?.querySelector('[data-painel-fechar]')?.addEventListener('click', () => {
  const nome = casaDoMapa();
  tirarCasa();
  (marcaDe.get(nome) ?? naLista.get(nome))?.focus({ preventScroll: true });
});
painel?.querySelector('[data-painel-agenda]')?.addEventListener('click', () => {
  const agenda = pegar('#agenda');
  const gaveta = agenda.closest('details');
  if (gaveta) gaveta.open = true;
  (gaveta ?? agenda).scrollIntoView({ behavior: 'smooth' });
});
