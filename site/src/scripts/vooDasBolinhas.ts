// Abrir a gaveta dos vereadores: cada bolinha da pista voa até a cadeira do vereador no plenário;
// fechar faz o caminho de volta. As cadeiras moram num SVG, que as View Transitions não alcançam,
// então o voo é feito à mão: cópias das bolinhas numa camada por cima da página, do lugar de
// partida ao de chegada, e as de verdade escondidas enquanto isso.
//
// Bolinha e cadeira se acham pelo id do vereador ([data-bolinha] e .cadeira[data-cartao-valor]):
// a ordem e o desenho do plenário podem mudar sem quebrar o voo. Até 600 ms, como pede o dossiê, e
// nada com prefers-reduced-motion.
import { escala } from './dom';

const semMovimento = matchMedia('(prefers-reduced-motion: reduce)');
const DURACAO = 420;
/** O atraso entre uma bolinha e a seguinte; o total fica abaixo de 600 ms. */
const ESCALONADO = 4;

type Ponto = { el: Element; caixa: DOMRect };

const visivel = (r: DOMRect) => r.width > 0 && r.height > 0;

function caixas(els: Element[]) {
  return new Map(els.map((el) => [el, el.getBoundingClientRect()]));
}

function voar(pares: [Ponto, Ponto, string][], esconder: Element[]) {
  const z = escala();
  const camada = document.createElement('div');
  camada.className = 'voo-das-bolinhas';
  camada.setAttribute('aria-hidden', 'true');
  Object.assign(camada.style, { position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '50' });
  for (const el of esconder) (el as HTMLElement).style.visibility = 'hidden';
  const voos = pares.map(([de, para, cor], i) => {
    const b = document.createElement('span');
    const { left, top, width, height } = de.caixa;
    Object.assign(b.style, {
      position: 'absolute',
      left: `${left / z}px`,
      top: `${top / z}px`,
      width: `${width / z}px`,
      height: `${height / z}px`,
      borderRadius: '50%',
      background: cor,
    });
    camada.append(b);
    const dx = (para.caixa.left + para.caixa.width / 2 - (left + width / 2)) / z;
    const dy = (para.caixa.top + para.caixa.height / 2 - (top + height / 2)) / z;
    const s = para.caixa.width / width;
    return b.animate([{ transform: 'none' }, { transform: `translate(${dx}px, ${dy}px) scale(${s})` }], {
      duration: DURACAO,
      delay: i * ESCALONADO,
      easing: 'cubic-bezier(0.4, 0, 0.2, 1)',
      fill: 'forwards',
    });
  });
  document.body.append(camada);
  Promise.all(voos.map((v) => v.finished)).finally(() => {
    for (const el of esconder) (el as HTMLElement).style.visibility = '';
    camada.remove();
  });
}

for (const gaveta of document.querySelectorAll<HTMLDetailsElement>('details[data-gaveta]')) {
  const bolinhas = [...gaveta.querySelectorAll<HTMLElement>('[data-bolinha]')];
  if (!bolinhas.length) continue;
  const cadeiraDe = new Map(
    [...gaveta.querySelectorAll<SVGGElement>('[data-hemiciclo] .cadeira[data-cartao-valor]')].map((c) => [
      c.dataset.cartaoValor!,
      c,
    ]),
  );
  // O círculo de dentro: a caixa dele já vem com o tamanho escolhido (votos, projetos, gênero).
  const assento = (c: SVGGElement) => c.querySelector('circle') ?? c;

  gaveta.querySelector('summary')?.addEventListener('click', (e) => {
    if (semMovimento.matches || e.defaultPrevented || gaveta.hasAttribute('data-meia')) return;
    const pares = bolinhas.flatMap((b) => {
      const c = cadeiraDe.get(b.dataset.bolinha!);
      return c ? [[b, assento(c)] as const] : [];
    });
    if (!pares.length) return;
    e.preventDefault();
    const abrir = !gaveta.open;
    const origens = caixas(pares.map(([b, c]) => (abrir ? b : c)));
    gaveta.open = abrir;
    // Se o plenário abriu abaixo da dobra, a gaveta sobe antes do voo, para o pouso ficar à vista;
    // a pista sobe junto, então a partida acompanha.
    if (abrir) {
      const fundo = Math.max(...pares.map(([, c]) => c.getBoundingClientRect().bottom));
      if (fundo > innerHeight) {
        const antes = gaveta.getBoundingClientRect().top;
        gaveta.scrollIntoView({ block: 'start', behavior: 'instant' });
        const subiu = gaveta.getBoundingClientRect().top - antes;
        for (const [el, r] of origens) origens.set(el, new DOMRect(r.x, r.y + subiu, r.width, r.height));
      }
    }
    const destinos = caixas(pares.map(([b, c]) => (abrir ? c : b)));
    const voos = pares.flatMap(([b, c]): [Ponto, Ponto, string][] => {
      const [de, para] = abrir ? [b, c] : [c, b];
      const caixaDe = origens.get(de)!;
      const caixaPara = destinos.get(para)!;
      if (!visivel(caixaDe) || !visivel(caixaPara)) return [];
      return [[{ el: de, caixa: caixaDe }, { el: para, caixa: caixaPara }, getComputedStyle(b).backgroundColor]];
    });
    if (voos.length) voar(voos, voos.map(([, para]) => para.el));
  });
}
