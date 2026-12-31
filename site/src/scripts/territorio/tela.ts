// O "Meu território" na página: a busca pelo bairro, os números de cada épico
// (components/territorio/Numeros.astro) e, na página própria, o mapa. Tudo é o mesmo filtro:
// clicar num ponto, no mapa ou digitar o bairro dá no mesmo.
import {
  acharBairro,
  comparar,
  contarObras,
  degraus,
  escrever,
  placar,
  type Numero,
  type Obras,
} from '../../lib/noTerritorio';
import { pegar, todos } from '../dom';
import { escolherTerritorio, territorioEscolhido } from './estado';

interface Dados {
  territorios: Record<string, { nome: string; bairros: string[]; moradores: number }>;
  bairros: Record<string, string[]>;
  numeros: (Numero & { nome: string })[];
  obras: Obras;
}
const { territorios, bairros, numeros, obras } = JSON.parse(
  document.getElementById('dados-do-territorio')!.textContent!,
) as Dados;
const lista = new Intl.ListFormat('pt-BR');
/** "Alto Vera Cruz, Taquaril e vizinhos": com três, há outros além deles. */
const osBairros = (b: string[]) => (b.length < 3 ? lista.format(b) : `${b.join(', ')} e vizinhos`);
const comBairros = (t: string) => `${territorios[t].nome} (${territorios[t].bairros[0]})`;

// Os textos da cidade toda, como vieram da montagem: é a eles que se volta ao limpar.
const original = new Map<Element, string>();
function escrita(el: Element, texto: string | null) {
  if (!original.has(el)) original.set(el, el.innerHTML);
  if (texto === null) el.innerHTML = original.get(el)!;
  else el.textContent = texto;
}

// A busca ----------------------------------------------------------------------------------------

const campo = pegar<HTMLInputElement>('[data-escolha-bairro]');
const resultado = pegar('[data-escolha-resultado]');
const limpar = pegar('[data-escolha-limpar]');
let bairroDigitado = '';

function procurar() {
  const bairro = acharBairro(Object.keys(bairros), campo.value);
  if (!bairro) {
    if (campo.value.trim()) {
      escrita(resultado, 'Não achei esse bairro. Escolha um nome da lista que aparece enquanto você digita.');
    }
    return;
  }
  campo.value = bairro;
  bairroDigitado = bairro;
  escolherTerritorio(bairros[bairro][0]);
}
pegar<HTMLFormElement>('[data-escolha-form]').addEventListener('submit', (e) => {
  e.preventDefault();
  procurar();
});
// Escolher na lista do navegador já vale, sem apertar "Ver".
campo.addEventListener('input', (e) => {
  if (!(e instanceof InputEvent) || e.inputType === 'insertReplacementText') procurar();
});
limpar.addEventListener('click', () => escolherTerritorio(''));

function mostrarEscolha(t: string) {
  limpar.hidden = !t;
  if (!t) {
    campo.value = bairroDigitado = '';
    escrita(resultado, null);
    return;
  }
  // Veio do mapa ou de um ponto: o bairro digitado antes já não vale.
  if (bairroDigitado && !bairros[bairroDigitado].includes(t)) campo.value = bairroDigitado = '';
  const { nome, bairros: maiores } = territorios[t];
  escrita(resultado, `Seu território: ${nome} (${osBairros(maiores)}).`);
  const outros = bairroDigitado ? bairros[bairroDigitado].filter((x) => x !== t) : [];
  if (outros.length) {
    resultado.append(` Parte do bairro ${bairroDigitado} fica em outro: `);
    outros.forEach((o, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = territorios[o].nome;
      b.addEventListener('click', () => escolherTerritorio(o));
      resultado.append(i ? ' e ' : '', b);
    });
    resultado.append('.');
  }
}

// Os números -------------------------------------------------------------------------------------

const MARGEM = 9;
const linhas = todos('[data-numero]').map((el) => {
  const n = numeros.find((x) => x.id === el.dataset.numero)!;
  const faixa = pegar('[data-faixa]', el);
  const svg = faixa.querySelector<SVGSVGElement>('svg')!;
  const largura = svg.viewBox.baseVal.width;
  const [de, ate] = [Number(faixa.dataset.de), Number(faixa.dataset.ate)];
  const x = (v: number) => MARGEM + ((v - de) / (ate - de)) * (largura - 2 * MARGEM);
  const voce = svg.querySelector<SVGCircleElement>('.voce')!;
  const alvo = svg.querySelector<SVGCircleElement>('.alvo')!;
  const dica = pegar('[data-faixa-dica]', el);

  /** O território do ponto mais perto do cursor. */
  const perto = (e: PointerEvent | MouseEvent) => {
    const r = svg.getBoundingClientRect();
    const onde = ((e.clientX - r.left) / r.width) * largura;
    return Object.entries(n.valores).reduce((a, b) =>
      Math.abs(x(b[1]) - onde) < Math.abs(x(a[1]) - onde) ? b : a,
    );
  };
  svg.addEventListener('pointermove', (e) => {
    const [t, v] = perto(e);
    alvo.setAttribute('cx', String(x(v)));
    alvo.setAttribute('visibility', 'visible');
    escrita(dica, `${comBairros(t)}: ${escrever(n, v)}`);
  });
  svg.addEventListener('pointerleave', () => {
    alvo.setAttribute('visibility', 'hidden');
    escrita(dica, null);
  });
  svg.addEventListener('click', (e) => escolherTerritorio(perto(e)[0]));

  return (t: string) => {
    const v = t ? n.valores[t] : undefined;
    voce.setAttribute('visibility', v === undefined ? 'hidden' : 'visible');
    if (v !== undefined) voce.setAttribute('cx', String(x(v)));
    escrita(pegar('[data-numero-valor]', el), t ? (v === undefined ? 'Sem dado' : escrever(n, v)) : null);
    const [veredito, resto] = t ? comparar(n, t) : [null, null];
    escrita(pegar('[data-numero-situacao]', el), veredito);
    escrita(pegar('[data-numero-compara]', el), resto);
  };
});

function mostrarObras(t: string) {
  for (const el of todos('[data-obras]')) {
    const o = t ? contarObras(obras, t) : null;
    escrita(pegar('[data-obras-valor]', el), o && o.valor);
    escrita(pegar('[data-obras-diz]', el), o && o.diz);
    escrita(pegar('[data-obras-detalhe]', el), o && o.detalhe);
  }
}

// O mapa e o título, só na página do Meu território ------------------------------------------------

const mapa = document.querySelector<HTMLElement>('[data-mapa]');
const areas = mapa ? [...mapa.querySelectorAll<SVGPathElement>('[data-area]')] : [];
const botoes = todos<HTMLButtonElement>('[data-pintar]');
let pintado = numeros.find((n) => n.id === mapa?.dataset.mapaNumero);

function dizerNoMapa(t: string) {
  if (!mapa || !pintado) return;
  const v = pintado.valores[t];
  escrita(
    pegar('[data-mapa-dica]', mapa),
    t ? `${comBairros(t)}: ${v === undefined ? 'sem dado' : escrever(pintado, v)}` : null,
  );
}
function pintar(id: string) {
  if (!mapa) return;
  const n = (pintado = numeros.find((x) => x.id === id)!);
  const d = degraus(n);
  mapa.style.setProperty('--cor', `var(--epico-${n.epico})`);
  pegar('[data-mapa-nome]', mapa).textContent = n.nome;
  let falta = false;
  for (const a of areas) {
    const v = n.valores[a.dataset.area!];
    falta ||= v === undefined;
    a.dataset.degrau = v === undefined ? 'x' : String(d.de(v));
  }
  const itens = todos('[data-mapa-legenda] > span', mapa);
  itens.forEach((item, i) => {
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
  for (const b of botoes) {
    const este = b.dataset.pintar === id;
    b.setAttribute('aria-pressed', String(este));
    b.textContent = este ? 'No mapa agora' : 'Pintar o mapa com este número';
  }
  dizerNoMapa(territorioEscolhido());
}
for (const b of botoes) {
  b.addEventListener('click', () => {
    pintar(b.dataset.pintar!);
    // No celular o mapa fica lá em cima, fora da vista.
    const r = mapa!.getBoundingClientRect();
    if (r.bottom < 80) mapa!.scrollIntoView({ block: 'center' });
  });
}
for (const a of areas) {
  const t = a.dataset.area!;
  a.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && dizerNoMapa(t));
  a.addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && dizerNoMapa(territorioEscolhido()));
  a.addEventListener('click', () => escolherTerritorio(territorioEscolhido() === t ? '' : t));
}

function mostrarLugar(t: string) {
  const titulo = document.querySelector('[data-lugar-nome]');
  if (!titulo || !mapa) return;
  escrita(titulo, t ? territorios[t].nome : null);
  const linha = pegar('[data-lugar-bairros]');
  const conta = pegar('[data-lugar-placar]');
  conta.hidden = !t;
  const area = areas.find((a) => a.dataset.area === t);
  mapa.querySelector('[data-mapa-contorno]')!.setAttribute('d', area?.getAttribute('d') ?? '');
  dizerNoMapa(t);
  if (!t) {
    escrita(linha, null);
    return;
  }
  const { bairros: maiores, moradores } = territorios[t];
  escrita(
    linha,
    `${osBairros(maiores)}. ${moradores.toLocaleString('pt-BR')} moradores no Censo 2022.`,
  );
  const p = placar(numeros, t);
  const quantos = (n: number) => (n === 1 ? '1 número' : `${n} números`);
  const partes = [
    p.melhor > 0 && `melhor que a cidade em ${quantos(p.melhor)}`,
    p.pior > 0 && `pior em ${quantos(p.pior)}`,
    p.igual > 0 && `parecido em ${quantos(p.igual)}`,
  ].filter((x) => x !== false);
  const frase = lista.format(partes);
  conta.textContent = `${frase[0].toUpperCase()}${frase.slice(1)}.`;
}

// Tudo junto -------------------------------------------------------------------------------------

function mostrar(t: string) {
  const este = t in territorios ? t : '';
  mostrarEscolha(este);
  for (const linha of linhas) linha(este);
  mostrarObras(este);
  mostrarLugar(este);
  for (const bloco of todos('[data-so-com-territorio]')) bloco.hidden = !este;
  for (const el of todos('[data-territorio-nome]')) el.textContent = este ? territorios[este].nome : '';
  const link = document.querySelector<HTMLAnchorElement>('[data-escolha-pagina]');
  if (link) link.href = `/meu-territorio/${este ? `?territorio=${este}` : ''}`;
}
document.addEventListener('territorio', (e) => mostrar((e as CustomEvent<string>).detail));
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && mapa && territorioEscolhido() && document.activeElement !== campo) escolherTerritorio('');
});
if (pintado) pintar(pintado.id);
if (territorioEscolhido()) mostrar(territorioEscolhido());
