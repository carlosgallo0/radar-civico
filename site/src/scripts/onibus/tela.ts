// "Um dia de BH, de ônibus": a hora move o mapa; escolher uma região (na lista ou no mapa) troca
// a pergunta para "aonde vai quem sai dali". A região fica no endereço (?de=Barreiro).
import { da, horaDe, paraOndeVao, saldoPorExtenso, tamanho, type Regiao } from '../../lib/contaDeOnibus';
import { marcar, pegar, todos } from '../dom';
import { territorioEscolhido } from '../territorio/estado';

interface Dados {
  inicio: number;
  cheio: number;
  lugares: { regiao: string; saldo: number[] }[];
  regioes: Regiao[];
}
const dados: Dados = JSON.parse(pegar('#dados-do-onibus').textContent!);
const tela = pegar('[data-on]');
const svg = tela.querySelector<SVGSVGElement>('.on-mapa')!;
const grupos = Array.from(svg.querySelectorAll<SVGGElement>('[data-on-lugar]'));
const hexagonos = grupos.map((g) => ({
  g,
  lugar: Number(g.dataset.onLugar),
  hex: g.querySelector<SVGPathElement>('.on-hex')!,
}));
const regua = pegar<HTMLInputElement>('[data-on-regua]', tela);
const hora = pegar('[data-on-hora]', tela);
const dica = pegar('[data-on-dica]', tela);
const tempo = pegar('[data-on-tempo]', tela);
const destino = pegar('[data-on-destino]', tela);
const voltar = pegar('[data-on-voltar]', tela);
const legenda = pegar('[data-on-legenda]', tela);
const mapa = svg.closest('section')!;
const tocar = pegar('[data-on-tocar]', tela);
const vao = pegar('[data-on-vao]', tela);
const barras = todos('.on-barras i', tela);
const botoes = todos('[data-on-regiao]', tela);
const DICA_DO_DIA = dica.textContent!;
const dicaParada = () => (regiao ? 'Quanto maior o hexágono, mais gente vai para lá.' : DICA_DO_DIA);

let regiao: Regiao | undefined;
let relogio = 0;

function desenhar(valor: (lugar: number) => number, cheio: number) {
  for (const { hex, lugar } of hexagonos) {
    const v = valor(lugar);
    hex.classList.toggle('saiu', v < 0);
    hex.style.setProperty('--t', String(tamanho(v, cheio)));
  }
}

function mostrarHora() {
  const i = Number(regua.value);
  const nome = horaDe(i, dados.inicio);
  hora.textContent = nome;
  regua.setAttribute('aria-valuetext', nome);
  barras.forEach((b, j) => b.classList.toggle('agora', j === i));
  desenhar((l) => dados.lugares[l].saldo[i], dados.cheio);
}

function parar() {
  clearInterval(relogio);
  relogio = 0;
  tocar.textContent = 'Ver o dia passar';
  hora.setAttribute('aria-live', 'polite');
}

function andar() {
  const fim = Number(regua.max);
  if (Number(regua.value) >= fim) return parar();
  regua.value = String(Number(regua.value) + 1);
  mostrarHora();
  if (Number(regua.value) >= fim) parar();
}

function escolher(nome: string, noEndereco = true) {
  parar();
  regiao = dados.regioes.find((r) => r.nome === nome);
  marcar(botoes, (b) => b.dataset.onRegiao === regiao?.nome);
  tempo.hidden = !!regiao;
  destino.hidden = !regiao;
  legenda.hidden = !!regiao;
  dica.textContent = dicaParada();
  if (regiao) {
    const vai = new Map(regiao.caminhos as [number, number][]);
    hora.textContent = `Saindo ${da(regiao.nome)}`;
    vao.textContent = paraOndeVao(regiao);
    // Cada região tem a sua régua: o destino mais procurado enche o hexágono e meio.
    desenhar((l) => vai.get(l) ?? 0, Math.max(...vai.values()) / 2.25);
  } else {
    vao.textContent = '';
    mostrarHora();
  }
  if (!noEndereco) return;
  const url = new URL(location.href);
  if (regiao) url.searchParams.set('de', regiao.nome);
  else url.searchParams.delete('de');
  history.replaceState(history.state, '', url);
}

regua.addEventListener('input', () => {
  parar();
  mostrarHora();
});
tocar.addEventListener('click', () => {
  if (relogio) return parar();
  regua.value = '0';
  mostrarHora();
  hora.setAttribute('aria-live', 'off');
  tocar.textContent = 'Parar';
  relogio = window.setInterval(andar, 550);
});
voltar.addEventListener('click', () => {
  escolher('');
  regua.focus();
});
for (const b of botoes) {
  b.addEventListener('click', () => {
    escolher(b.dataset.onRegiao === regiao?.nome ? '' : b.dataset.onRegiao!);
    // No celular o mapa fica acima da lista: sem isto, o toque pareceria não fazer nada.
    if (regiao && mapa.getBoundingClientRect().bottom < innerHeight / 2) mapa.scrollIntoView({ behavior: 'instant' });
  });
}

for (const { g, lugar } of hexagonos) {
  const l = dados.lugares[lugar];
  g.addEventListener('pointerenter', (e) => {
    if (e.pointerType !== 'mouse') return;
    if (regiao) {
      const n = (regiao.caminhos as [number, number][]).find(([i]) => i === lugar)?.[1];
      dica.textContent = `${l.regiao}: ${n ? `${n.toLocaleString('pt-BR')} viagens para cá` : 'quase ninguém vem para cá'}`;
    } else {
      dica.textContent = `${l.regiao}: ${saldoPorExtenso(l.saldo[Number(regua.value)], dados.inicio)}`;
    }
  });
  g.addEventListener('click', () => {
    if (dados.regioes.some((r) => r.nome === l.regiao)) escolher(l.regiao);
  });
}
svg.addEventListener('pointerleave', () => (dica.textContent = dicaParada()));

// Quem já escolheu o seu território vê qual linha é a sua.
const minha = dados.regioes.find((r) => r.nome === siglas(territorioEscolhido()));
if (minha)
  pegar(
    '[data-on-minha]',
    botoes.find((b) => b.dataset.onRegiao === minha.nome)!,
  ).hidden = false;
function siglas(t: string) {
  const nomes: Record<string, string> = {
    B: 'Barreiro',
    CS: 'Centro-Sul',
    HC: 'Centro-Sul',
    L: 'Leste',
    N: 'Norte',
    NE: 'Nordeste',
    NO: 'Noroeste',
    O: 'Oeste',
    P: 'Pampulha',
    VN: 'Venda Nova',
  };
  return nomes[t.replace(/\d/g, '')];
}

const doEndereco = new URL(location.href).searchParams.get('de');
if (doEndereco) escolher(doEndereco, false);
// O navegador lembra a posição da régua quando a página recarrega.
else if (regua.value !== regua.defaultValue) mostrarHora();
