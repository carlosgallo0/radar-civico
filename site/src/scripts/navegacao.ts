// As três faixas (eixos) e as instâncias, ou a visão por épicos. O endereço guarda onde se está:
// #cultura-bh, #epicos-bh (o mapa) ou #epicos-bh-saneamento_clima (o rio de um épico).
import { escala, marcar, pegar, todos } from './dom';
import { epicoEscolhido, escolherEpico, mudarInstancia } from './filtros';

const faixas = pegar('.faixas');
const matriz: Record<string, Record<string, number>> = JSON.parse(faixas.dataset.matriz!);
const eixos = todos('.eixo');
const instancias = todos('[data-instancia]');
const relevos = todos('[data-relevo]');
const barra = pegar('.barra');
// Provisório (15/12/2026): sem o botão de troca de visão, o endereço #epicos também não abre a
// visão por épicos; ela volta com o desenho novo, uma faixa por épico (backlog).
const VISAO_POR_EPICOS = false;
const visaoDeEpicos = VISAO_POR_EPICOS ? document.querySelector<HTMLElement>('#visao-epicos') : null;
const botoesDeVisao = todos('[data-visao]');
const navs = todos('[data-nav]');

const atual = { visao: 'eixos', eixo: 'economia', onde: 'bh' };
type Lugar = typeof atual;

const enderecoDe = ({ visao, eixo, onde }: Lugar) =>
  visao === 'epicos'
    ? `#epicos-${onde}${epicoEscolhido() ? `-${epicoEscolhido()}` : ''}`
    : `#${eixo}-${onde}`;

function lerEndereco(): Lugar | null {
  const [primeiro, onde, epico] = location.hash.slice(1).split('-');
  const lugar = onde && onde in matriz.economia ? onde : 'bh';
  if (primeiro === 'epicos' && visaoDeEpicos) {
    escolherEpico(epico && document.querySelector(`[data-ver-epico="${epico}"]`) ? epico : '');
    return { visao: 'epicos', eixo: atual.eixo, onde: lugar };
  }
  if (!(primeiro in matriz)) return null;
  return { visao: 'eixos', eixo: primeiro, onde: lugar };
}

/** O CSS faz o resto: o relevo que sai desce e o que entra sobe. */
function mostrarRelevo(qual: string) {
  for (const r of relevos) r.classList.toggle('de-pe', r.dataset.relevo === qual);
}

function mostrar({ visao, eixo, onde }: Lugar) {
  const trocouDeEixo = eixo !== atual.eixo;
  const trocouDeLugar = onde !== atual.onde;
  Object.assign(atual, { visao, eixo, onde });

  // As duas visões mostram o mesmo radar: uma por eixo, a outra por épico.
  const porEpico = visao === 'epicos';
  faixas.hidden = porEpico;
  if (visaoDeEpicos) visaoDeEpicos.hidden = !porEpico;
  marcar(botoesDeVisao, (b) => b.dataset.visao === visao);
  for (const nav of navs) nav.hidden = nav.dataset.nav !== visao;
  for (const link of todos<HTMLAnchorElement>('[data-ir-epico]')) {
    link.href = `#epicos-${onde}-${link.dataset.irEpico}`;
    if (porEpico && !link.dataset.subtema && link.dataset.irEpico === epicoEscolhido()) {
      link.setAttribute('aria-current', 'true');
    } else link.removeAttribute('aria-current');
  }

  for (const secao of eixos) {
    const aberta = secao.dataset.eixo === eixo;
    secao.classList.toggle('aberto', aberta);
    pegar('.lombada', secao).setAttribute('aria-expanded', String(aberta));
    pegar('[data-total]', secao).textContent = String(matriz[secao.dataset.eixo!][onde]);
  }
  marcar(instancias, (b) => b.dataset.instancia === onde);
  if (trocouDeLugar) mostrarRelevo(onde);
  const em = instancias.find((b) => b.dataset.instancia === onde)!.dataset.em!;
  for (const el of todos('h2 [data-em]')) el.textContent = em;
  for (const link of todos<HTMLAnchorElement>('.topo [data-ir]')) {
    link.href = `#${link.dataset.ir}-${onde}`;
    if (!porEpico && link.dataset.ir === eixo) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
  pegar<HTMLAnchorElement>('.marca').href = enderecoDe(atual);
  // Filtrar a página toda é pesado: espera o relevo começar a se mexer, para ele não engasgar.
  if (trocouDeLugar) requestAnimationFrame(() => setTimeout(() => mudarInstancia(atual.onde)));
  else mudarInstancia(onde);
  return trocouDeEixo;
}

/** Leva ao começo das faixas (ou da visão por épicos), abaixo da barra fixa. */
function irParaAsFaixas() {
  (faixas.hidden ? visaoDeEpicos : faixas)?.scrollIntoView();
}

function ir(destino: Lugar, { rolar = true } = {}) {
  history.pushState(null, '', enderecoDe(destino));
  mostrar(destino);
  if (rolar) irParaAsFaixas();
}

/** Abre outra faixa no mesmo lugar, sem rolar a página. */
export function abrirEixo(eixo: string) {
  if (eixo !== atual.eixo || atual.visao !== 'eixos') ir({ ...atual, visao: 'eixos', eixo }, { rolar: false });
}

/** Abre uma faixa num lugar, sem rolar a página: quem chama leva até o que quer mostrar. */
export function irPara(eixo: string, onde: string) {
  ir({ visao: 'eixos', eixo, onde }, { rolar: false });
}

/** Abre uma faixa já filtrada pelo épico do chapéu (vem do mapa dos épicos). */
export function verEixo(eixo: string) {
  ir({ ...atual, visao: 'eixos', eixo });
  pegar('h2', pegar(`.eixo.${eixo}`)).focus({ preventScroll: true });
}

/** Abre o rio de um épico; sem épico, o mapa. */
export function verEpico(epico: string, subtema = '') {
  escolherEpico(epico, subtema);
  // Com a visão por épicos escondida, o épico só filtra as faixas.
  if (!visaoDeEpicos) return;
  ir({ ...atual, visao: 'epicos' });
  pegar<HTMLElement>(epico ? `[data-rio-de="${epico}"] h2` : '#mapa-titulo').focus({ preventScroll: true });
}

// Um link com ?vereador= aponta para uma cadeira na faixa de Política: abre a faixa dela.
document.addEventListener('cartao:revelar', (e) => {
  const secao = (e.target as Element).closest<HTMLElement>('.eixo');
  if (secao?.dataset.eixo) abrirEixo(secao.dataset.eixo);
});

for (const secao of eixos) {
  pegar('.lombada', secao).addEventListener('click', () => {
    ir({ ...atual, eixo: secao.dataset.eixo! });
    pegar('h2', secao).focus({ preventScroll: true });
  });
}
for (const botao of instancias) {
  // Trocar de instância não tira ninguém do topo da página.
  botao.addEventListener('click', () =>
    ir({ ...atual, onde: botao.dataset.instancia! }, { rolar: scrollY > barra.offsetTop * escala() }),
  );
}
// Escondido: o duplo clique no nome do lugar passa para o próximo relevo dele, e no fim volta ao primeiro.
const relevosDe: Record<string, string[]> = {
  bh: ['bh', 'piedade'],
  mg: ['mg', 'minas'],
  br: ['br', 'rio'],
  mundo: ['mundo', 'europa', 'asia', 'africa', 'oceanos'],
};
for (const botao of instancias) {
  botao.addEventListener('dblclick', () => {
    const fila = relevosDe[botao.dataset.instancia!];
    const agora = relevos.find((r) => r.classList.contains('de-pe'))!.dataset.relevo!;
    mostrarRelevo(fila[(fila.indexOf(agora) + 1) % fila.length]);
  });
}
for (const link of todos<HTMLAnchorElement>('[data-nav="eixos"] a')) {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    const [eixo, onde] = link.hash.slice(1).split('-');
    ir({ visao: 'eixos', eixo, onde });
    link.blur(); // fecha a caixinha
  });
}
for (const link of todos<HTMLAnchorElement>('[data-ir-epico]')) {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    verEpico(link.dataset.irEpico!, link.dataset.subtema);
    link.blur();
  });
}
for (const botao of botoesDeVisao) {
  botao.addEventListener('click', () => {
    if (botao.dataset.visao !== atual.visao) ir({ ...atual, visao: botao.dataset.visao! });
  });
}
// Na visão por épicos, o épico do chapéu entra no endereço: dá para guardar o rio de um épico.
document.addEventListener('epico', () => {
  if (atual.visao !== 'epicos') return;
  history.replaceState(null, '', enderecoDe(atual));
  pegar<HTMLAnchorElement>('.marca').href = enderecoDe(atual);
  for (const link of todos('[data-ir-epico]:not([data-subtema])')) {
    if (link.dataset.irEpico === epicoEscolhido()) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
});
// A busca mora no topo, longe do que ela filtra: ao começar a escrever, a página desce até as faixas.
// No celular o topo não fica preso, e descer esconderia o campo: só com o Enter.
const busca = pegar<HTMLInputElement>('#busca');
const topoPreso = matchMedia('(min-width: 761px)');
let tinhaBusca = false;
busca.addEventListener('input', () => {
  if (busca.value && !tinhaBusca && topoPreso.matches) irParaAsFaixas();
  tinhaBusca = !!busca.value;
});
busca.addEventListener('keydown', (e) => {
  if (e.key !== 'Enter' || !busca.value) return;
  if (!topoPreso.matches) busca.blur(); // fecha o teclado
  irParaAsFaixas();
});
pegar('.marca').addEventListener('click', (e) => {
  e.preventDefault();
  window.scrollTo({ top: 0, behavior: 'smooth' });
});
addEventListener('popstate', () =>
  mostrar(lerEndereco() ?? { visao: 'eixos', eixo: 'economia', onde: 'bh' }),
);

// Abre onde o endereço manda; sem endereço, em Economia, espaço e vida de BH+.
const inicial = lerEndereco();
mostrar(inicial ?? atual);
if (inicial) irParaAsFaixas();

// A barra fixa cresce com o chapéu (os subtemas aparecem quando se escolhe um épico):
// o que vem embaixo dela precisa saber a altura de verdade.
new ResizeObserver(() => {
  document.documentElement.style.setProperty('--barra', `${barra.offsetHeight}px`);
}).observe(barra);
