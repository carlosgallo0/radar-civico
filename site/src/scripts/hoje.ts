// O resumo do dia: quantos eventos e votações há hoje e, no cabeçalho, a data e a temperatura quando
// a capa sai da tela. O dia é o de quem lê, em Brasília: a página pode ter sido montada ontem.
import { diaDe } from './calendario';
import { pegar, todos } from './dom';
import { quantosHoje, verODia } from './filtros';
import { abrirGavetaDe } from './gavetas';
import { irPara } from './navegacao';

const resumos = todos('[data-resumo-do-dia]');
const votacoes: Record<string, number> = JSON.parse(resumos[0].dataset.votacoes!);
const extenso = new Intl.DateTimeFormat('pt-BR', {
  weekday: 'short', day: 'numeric', month: 'short', timeZone: 'America/Sao_Paulo',
});

/** Zero não se diz: o link some. */
function contar(link: HTMLElement, n: number, um: string, varios: string, onde = '') {
  link.hidden = n === 0;
  const numero = document.createElement('b');
  numero.textContent = String(n);
  link.replaceChildren(numero, ` ${n === 1 ? um : varios}`);
  if (!onde) return;
  const lugar = document.createElement('span');
  lugar.className = 'na-camara';
  lugar.textContent = ` ${onde}`;
  link.append(lugar);
}

let desenhado = '';
function desenhar() {
  const hoje = diaDe(new Date());
  const eventos = quantosHoje(hoje);
  if (desenhado === `${hoje} ${eventos}`) return;
  desenhado = `${hoje} ${eventos}`;
  const votos = votacoes[hoje] ?? 0;
  for (const resumo of resumos) {
    contar(pegar('[data-ver-hoje="eventos"]', resumo), eventos, 'evento', 'eventos');
    contar(pegar('[data-ver-hoje="votacoes"]', resumo), votos, 'votação', 'votações', 'na Câmara');
    const doDia = pegar('[data-do-dia]', resumo);
    doDia.hidden = eventos + votos === 0;
    const data = resumo.querySelector<HTMLTimeElement>('[data-hoje-data]');
    if (data) {
      data.dateTime = hoje;
      data.textContent = extenso.format(new Date()).replaceAll('.', '').replace(' de ', ' ');
    }
    for (const t of todos('[data-tempo-de]', resumo)) t.hidden = t.dataset.tempoDe !== hoje;
    resumo.hidden = doDia.hidden && !data;
  }
}
desenhar();
setInterval(desenhar, 60_000); // o que começou sai da conta, e o dia vira à meia-noite

for (const link of todos('[data-ver-hoje]')) {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    const deEventos = link.dataset.verHoje === 'eventos';
    irPara(deEventos ? 'cultura' : 'politica', 'bh');
    if (deEventos) verODia('hoje');
    // Trocar de lugar filtra a página no quadro seguinte (navegacao.ts): a gaveta só existe depois.
    requestAnimationFrame(() => setTimeout(() => abrirGavetaDe(deEventos ? 'cultura-agenda' : 'casa')));
  });
}

// A capa já diz a data e o tempo: o cabeçalho só repete quando ela sai da tela.
const topo = pegar('.topo');
const aoRolar = pegar('[data-ao-rolar]', topo);
new IntersectionObserver(
  ([capa]) => {
    const rolou = !capa.isIntersecting;
    topo.classList.toggle('rolou', rolou);
    aoRolar.inert = !rolou;
  },
  { rootMargin: '-60px 0px 0px' },
).observe(pegar('.capa-texto'));
