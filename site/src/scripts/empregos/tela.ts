// "Quantos empregos cabem em uma hora?": um meio de transporte e um bairro por vez, e os dois mexem
// em tudo: no mapa, nas barras e nas faixas de renda. Ficam no endereço (?bairro=Castelo&de=2).
import { camadas, desenhoDe, maisPerto, porcento, quantos, type Lugar } from '../../lib/contaDeEmpregos';
import { marcar, pegar, todos } from '../dom';

interface Dados {
  total: number;
  bh: number[];
  decis: number[][];
  hexagono: string;
  meios: string[];
  bairros: { nome: string; parte: number[]; hex: number[] }[];
  lugares: Lugar[];
}
const dados: Dados = JSON.parse(pegar('#dados-dos-empregos').textContent!);
const tela = pegar('[data-em]');
const svg = tela.querySelector<SVGSVGElement>('.em-mapa')!;
const tons = Array.from(svg.querySelectorAll<SVGPathElement>('[data-em-tom]'));
const contorno = svg.querySelector<SVGPathElement>('[data-em-bairro]')!;
const lista = pegar<HTMLSelectElement>('[data-em-lista]', tela);
const titulo = pegar('[data-em-titulo]', tela);
const dica = pegar('[data-em-dica]', tela);
const como = pegar('[data-em-como]', tela);
const botoes = todos('[data-em-meio]', tela);
const colunas = pegar('[data-em-colunas]', tela);
const DICA = dica.textContent!;

let meio = 0;

function mostrar(noEndereco = true) {
  const bairro = lista.value === '' ? undefined : dados.bairros[Number(lista.value)];
  const partes = bairro?.parte ?? dados.bh;
  titulo.textContent = bairro ? `Em uma hora, saindo do bairro ${bairro.nome}` : 'Em uma hora, na média de BH';
  marcar(botoes, (b) => Number(b.dataset.emMeio) === meio);
  botoes.forEach((b, i) => {
    pegar('[data-em-parte]', b).textContent = porcento(partes[i]);
    pegar('[data-em-quantos]', b).textContent = `${quantos(partes[i], dados.total)} empregos`;
    pegar('.em-trilho i', b).style.width = `${partes[i]}%`;
  });
  camadas(dados.lugares, meio, dados.hexagono).forEach((d, i) => tons[i].setAttribute('d', d));
  contorno.setAttribute(
    'd',
    bairro ? desenhoDe(bairro.hex.map((i) => dados.lugares[i]), dados.hexagono) : '',
  );
  // O mapa pode estar longe das barras: a resposta também fica em cima dele.
  dica.textContent = bairro ? `${bairro.nome}, ${dados.meios[meio]}: ${porcento(partes[meio])} dos empregos.` : DICA;
  como.textContent = dados.meios[meio];
  Array.from(colunas.children).forEach((c, i) => {
    const v = dados.decis[i][meio];
    (c as HTMLElement).style.setProperty('--v', String(v));
    c.querySelector('b')!.textContent = `${Math.round(v)}%`;
  });
  colunas.setAttribute(
    'aria-label',
    `Do mais pobre ao mais rico: ${dados.decis.map((d) => porcento(d[meio])).join(', ')}.`,
  );
  if (!noEndereco) return;
  const url = new URL(location.href);
  if (bairro) url.searchParams.set('bairro', bairro.nome);
  else url.searchParams.delete('bairro');
  if (meio) url.searchParams.set('de', String(meio));
  else url.searchParams.delete('de');
  history.replaceState(history.state, '', url);
}

for (const b of botoes) {
  b.addEventListener('click', () => {
    meio = Number(b.dataset.emMeio);
    mostrar();
  });
}
lista.addEventListener('change', () => mostrar());
svg.addEventListener('click', (e) => {
  const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM()!.inverse());
  const i = maisPerto(dados.lugares, p.x, p.y, 8);
  const bairro = i < 0 ? '' : String(dados.lugares[i][2]);
  lista.value = bairro === lista.value ? '' : bairro;
  mostrar();
});

const pedido = new URL(location.href).searchParams;
const i = dados.bairros.findIndex((b) => b.nome === pedido.get('bairro'));
if (i >= 0) lista.value = String(i);
if (dados.meios[Number(pedido.get('de'))]) meio = Number(pedido.get('de'));
if (meio || lista.value) mostrar(false);
