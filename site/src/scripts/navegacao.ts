// As três faixas (eixos) e as instâncias. O endereço guarda onde se está: #cultura-bh.
import { marcar, pegar, todos } from './dom';
import { mudarInstancia } from './filtros';

const faixas = pegar('.faixas');
const matriz: Record<string, Record<string, number>> = JSON.parse(faixas.dataset.matriz!);
const eixos = todos('.eixo');
const instancias = todos('[data-instancia]');
const relevos = todos('[data-relevo]');
const barra = pegar('.barra');

const atual = { eixo: 'economia', onde: 'bh' };

function lerEndereco() {
  const [eixo, onde] = location.hash.slice(1).split('-');
  if (!(eixo in matriz)) return null;
  return { eixo, onde: onde in matriz[eixo] ? onde : 'bh' };
}

/** O CSS faz o resto: o relevo que sai desce e o que entra sobe. */
function mostrarRelevo(qual: string) {
  for (const r of relevos) r.classList.toggle('de-pe', r.dataset.relevo === qual);
}

function mostrar({ eixo, onde }: typeof atual) {
  const trocouDeEixo = eixo !== atual.eixo;
  const trocouDeLugar = onde !== atual.onde;
  Object.assign(atual, { eixo, onde });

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
    if (link.dataset.ir === eixo) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
  }
  pegar<HTMLAnchorElement>('.marca').href = `#${eixo}-${onde}`;
  // Filtrar a página toda é pesado: espera o relevo começar a se mexer, para ele não engasgar.
  if (trocouDeLugar) requestAnimationFrame(() => setTimeout(() => mudarInstancia(atual.onde)));
  else mudarInstancia(onde);
  return trocouDeEixo;
}

/** Leva ao começo das faixas, logo abaixo da barra fixa. */
function irParaAsFaixas() {
  faixas.scrollIntoView();
}

function ir(destino: typeof atual, { rolar = true } = {}) {
  history.pushState(null, '', `#${destino.eixo}-${destino.onde}`);
  mostrar(destino);
  if (rolar) irParaAsFaixas();
}

/** Abre outra faixa no mesmo lugar, sem rolar a página. */
export function abrirEixo(eixo: string) {
  if (eixo !== atual.eixo) ir({ ...atual, eixo }, { rolar: false });
}

for (const secao of eixos) {
  pegar('.lombada', secao).addEventListener('click', () => {
    ir({ ...atual, eixo: secao.dataset.eixo! });
    pegar('h2', secao).focus({ preventScroll: true });
  });
}
for (const botao of instancias) {
  // Trocar de instância não tira ninguém do topo da página.
  botao.addEventListener('click', () =>
    ir({ ...atual, onde: botao.dataset.instancia! }, { rolar: scrollY > barra.offsetTop }),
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
for (const link of todos<HTMLAnchorElement>('.topo nav a')) {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    const [eixo, onde] = link.hash.slice(1).split('-');
    ir({ eixo, onde });
    link.blur(); // fecha a caixinha
  });
}
pegar('.marca').addEventListener('click', (e) => {
  e.preventDefault();
  window.scrollTo({ top: 0, behavior: 'smooth' });
});
addEventListener('popstate', () => mostrar(lerEndereco() ?? { eixo: 'economia', onde: 'bh' }));

// Abre onde o endereço manda; sem endereço, em Economia, espaço e vida de BH+.
const inicial = lerEndereco();
mostrar(inicial ?? atual);
if (inicial) irParaAsFaixas();

// A marca aparece no cabeçalho quando o título grande sai da tela.
new IntersectionObserver(([alvo]) => {
  pegar('.topo').classList.toggle('rolou', !alvo.isIntersecting);
}, { rootMargin: '-60px 0px 0px' }).observe(pegar('h1'));
