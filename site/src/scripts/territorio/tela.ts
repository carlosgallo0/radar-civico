// A página Meu território. A região filtra os bairros; o bairro (ou o clique no mapa) escolhe o
// território; a lista se separa em pior e melhor que BH; abrir um número pinta o mapa com ele.
import {
  agrupar,
  contarObras,
  degraus,
  detalhar,
  escrever,
  type Grupo,
  type Numero,
  type Obras,
} from '../../lib/noTerritorio';
import { pegar, todos } from '../dom';
import { bairroEscolhido, escolherTerritorio, territorioEscolhido } from './estado';

interface Dados {
  territorios: Record<string, { nome: string; bairros: string[]; moradores: number }>;
  divididos: Record<string, string[]>;
  regioes: { nome: string; territorios: string[]; bairros: { nome: string; territorio: string }[] }[];
  numeros: (Numero & { nome: string })[];
  obras: Obras;
}
const { territorios, divididos, regioes, numeros, obras } = JSON.parse(
  document.getElementById('dados-do-territorio')!.textContent!,
) as Dados;
const lista = new Intl.ListFormat('pt-BR');
const osBairros = (t: string) => lista.format(territorios[t].bairros);
const lugarAtual = () => (territorioEscolhido() in territorios ? territorioEscolhido() : '');

// A escolha, em dois passos ----------------------------------------------------------------------

const daRegiao = pegar<HTMLSelectElement>('[data-regiao]');
const doBairro = pegar<HTMLSelectElement>('[data-bairro]');

function encherBairros(nome: string) {
  const r = regioes.find((x) => x.nome === nome);
  doBairro.disabled = !r;
  doBairro.replaceChildren(
    new Option(r ? 'Escolha' : 'Escolha a região', ''),
    ...(r?.bairros ?? []).map((b) => new Option(b.nome, b.nome)),
  );
}
daRegiao.addEventListener('change', () => {
  encherBairros(daRegiao.value);
  escolherTerritorio('');
});
doBairro.addEventListener('change', () => {
  const b = regioes.find((r) => r.nome === daRegiao.value)?.bairros.find((x) => x.nome === doBairro.value);
  escolherTerritorio(b?.territorio ?? '', b?.nome);
});
pegar('[data-limpar]').addEventListener('click', cidadeToda);

function cidadeToda() {
  daRegiao.value = '';
  encherBairros('');
  escolherTerritorio('');
}

/** Os dois campos acompanham a escolha que veio do mapa, do endereço ou da visita anterior. */
function acertarCampos(t: string, bairro: string) {
  if (!t) return;
  const regiao = regioes.find((r) => r.territorios.includes(t))!.nome;
  if (daRegiao.value !== regiao) {
    daRegiao.value = regiao;
    encherBairros(regiao);
  }
  doBairro.value = bairro;
}

// O título ---------------------------------------------------------------------------------------

const titulo = pegar('[data-lugar-nome]');
const linhaDoLugar = pegar('[data-lugar-linha]');
const semLugar = [titulo.textContent!, linhaDoLugar.textContent!];

function mostrarLugar(t: string, bairro: string) {
  pegar('[data-limpar]').hidden = !t;
  if (!t) {
    [titulo.textContent, linhaDoLugar.textContent] = semLugar;
    return;
  }
  const { bairros, moradores, nome } = territorios[t];
  titulo.textContent = bairro || osBairros(t);
  const vizinhos = bairro ? `Junto com ${lista.format(bairros.filter((b) => b !== bairro))}. ` : '';
  linhaDoLugar.textContent = `${vizinhos}${Math.round(moradores / 1000)} mil moradores (${nome}).`;
  const outro = bairro && divididos[bairro]?.find((x) => x !== t);
  if (!outro) return;
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = `Ver a parte perto de ${lista.format(territorios[outro].bairros.filter((x) => x !== bairro))}`;
  b.addEventListener('click', () => escolherTerritorio(outro, bairro));
  linhaDoLugar.append(` O bairro fica em dois territórios. `, b);
}

// A lista ----------------------------------------------------------------------------------------

const quadro = pegar('[data-numeros]');
const grupo = (g: Grupo | 'todos') => pegar(`[data-grupo="${g}"]`, quadro);
const MARGEM = 6;
const linhas = new Map(
  todos<HTMLDetailsElement>('[data-numero]', quadro).map((el) => [
    el.dataset.numero!,
    { el, n: numeros.find((x) => x.id === el.dataset.numero)! },
  ]),
);
const daObra = pegar<HTMLDetailsElement>('[data-obras]', quadro);

function mostrarNumeros(t: string) {
  quadro.classList.toggle('tn-com-lugar', !!t);
  pegar('[data-cabeca-aqui]', quadro).hidden = !t;
  for (const { el, n } of linhas.values()) {
    const v = t ? n.valores[t] : undefined;
    const valor = pegar('[data-numero-valor]', el);
    valor.hidden = v === undefined;
    if (v !== undefined) valor.textContent = escrever(n, v);
    pegar('[data-numero-frase]', el).textContent = escrever(n, v ?? n.bh);
    const mais = pegar('[data-numero-detalhe]', el);
    mais.hidden = v === undefined;
    mais.textContent = v === undefined ? '' : detalhar(n, t);
    const svg = el.querySelector<SVGSVGElement>('svg[data-de]')!;
    const voce = svg.querySelector('.tn-voce')!;
    voce.setAttribute('visibility', v === undefined ? 'hidden' : 'visible');
    if (v !== undefined) {
      const [de, ate] = [Number(svg.dataset.de), Number(svg.dataset.ate)];
      voce.setAttribute('cx', String(MARGEM + ((v - de) / (ate - de)) * (svg.viewBox.baseVal.width - 2 * MARGEM)));
    }
  }
  const valorDaObra = pegar('[data-obras-valor]', daObra);
  const detalheDaObra = pegar('[data-obras-detalhe]', daObra);
  valorDaObra.hidden = detalheDaObra.hidden = !t;
  if (t) {
    const o = contarObras(obras, t);
    valorDaObra.textContent = o.valor;
    detalheDaObra.textContent = o.detalhe;
  }

  grupo('todos').hidden = !!t;
  const sem = pegar('[data-sem]', quadro);
  if (!t) {
    grupo('todos').append(...numeros.map((n) => linhas.get(n.id)!.el), daObra);
    for (const g of ['pior', 'melhor', 'igual', 'situar'] as const) grupo(g).hidden = true;
    sem.hidden = true;
    return;
  }
  const separados = agrupar(numeros, t);
  for (const g of ['pior', 'melhor', 'igual', 'situar'] as const) {
    const daqui = separados[g].map((n) => linhas.get(n.id)!.el);
    if (g === 'situar') daqui.push(daObra);
    grupo(g).append(...daqui);
    grupo(g).hidden = daqui.length === 0;
    pegar('[data-grupo-conta]', grupo(g)).textContent = g === 'situar' ? '' : String(daqui.length);
  }
  // Sem dado aqui: some da lista e vira uma linha só. A linha escondida fica guardada em "todos".
  for (const n of separados.sem) {
    const { el } = linhas.get(n.id)!;
    el.open = false;
    grupo('todos').append(el);
  }
  sem.hidden = separados.sem.length === 0;
  sem.textContent = `Sem dado aqui: ${lista.format(
    separados.sem.map((n) => (n as Dados['numeros'][number]).nome.toLowerCase()),
  )}.`;
}

// O mapa -----------------------------------------------------------------------------------------

const mapa = pegar('[data-mapa]');
const dica = pegar('[data-mapa-dica]', mapa);
const semEscolha = dica.textContent!;
const areas = [...mapa.querySelectorAll<SVGPathElement>('[data-area]')];
let pintado: Dados['numeros'][number] | undefined;

function dizerNoMapa(t: string) {
  if (!t) {
    dica.textContent = pintado ? `${pintado.nome}, em cada território.` : semEscolha;
    return;
  }
  const v = pintado?.valores[t];
  // Sem número pintado, o nome do escolhido já está no título ao lado.
  dica.textContent = !pintado && t === lugarAtual() ? '' : `${osBairros(t)}${pintado ? `: ${v === undefined ? 'sem dado' : escrever(pintado, v)}` : ''}`;
}
function pintar(id: string | undefined) {
  pintado = numeros.find((x) => x.id === id);
  const legenda = pegar('[data-mapa-legenda]', mapa);
  legenda.hidden = !pintado;
  if (!pintado) {
    for (const a of areas) delete a.dataset.degrau;
  } else {
    const n = pintado;
    const d = degraus(n);
    mapa.style.setProperty('--cor', `var(--epico-${n.epico})`);
    let falta = false;
    for (const a of areas) {
      const v = n.valores[a.dataset.area!];
      falta ||= v === undefined;
      a.dataset.degrau = v === undefined ? 'x' : String(d.de(v));
    }
    todos('[data-mapa-legenda] > span', mapa).forEach((item, i) => {
      if ('semDado' in item.dataset) {
        item.hidden = !falta;
        return;
      }
      const g = d.grupos[i];
      item.hidden = !g;
      if (!g) return;
      const [de, ate] = [escrever(n, g.de), escrever(n, g.ate)];
      item.querySelector('span')!.textContent = de === ate ? de : `${de} a ${ate}`;
    });
  }
  realcar();
  dizerNoMapa(lugarAtual());
}
/** O contorno do escolhido e, enquanto só há região, os territórios dela. */
function realcar() {
  const t = lugarAtual();
  const daqui = regioes.find((r) => r.nome === daRegiao.value)?.territorios;
  for (const a of areas) {
    a.classList.toggle('tn-minha', a.dataset.area === t);
    a.classList.toggle('tn-fora', !t && !pintado && !!daqui && !daqui.includes(a.dataset.area!));
  }
  const area = areas.find((a) => a.dataset.area === t);
  mapa.querySelector('[data-mapa-contorno]')!.setAttribute('d', area?.getAttribute('d') ?? '');
}
for (const a of areas) {
  const t = a.dataset.area!;
  a.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && dizerNoMapa(t));
  a.addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && dizerNoMapa(lugarAtual()));
  a.addEventListener('click', () => (lugarAtual() === t ? cidadeToda() : escolherTerritorio(t)));
}
for (const { el } of linhas.values()) {
  el.addEventListener('toggle', () => {
    if (el.open) pintar(el.dataset.numero);
    else if (pintado?.id === el.dataset.numero) pintar(undefined);
  });
}

// Tudo junto -------------------------------------------------------------------------------------

function mostrar() {
  const t = lugarAtual();
  const bairro = t ? bairroEscolhido() : '';
  acertarCampos(t, bairro);
  mostrarLugar(t, bairro);
  mostrarNumeros(t);
  realcar();
  dizerNoMapa(t);
}
document.addEventListener('territorio', mostrar);
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && lugarAtual() && !(document.activeElement instanceof HTMLSelectElement)) cidadeToda();
});
// O navegador às vezes lembra o que estava nos campos ao recarregar: quem manda é a escolha guardada.
daRegiao.value = '';
encherBairros('');
mostrar();
