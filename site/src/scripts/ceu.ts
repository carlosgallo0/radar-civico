// O céu da capa: um arco do nascer ao pôr; de dia, o sol anda por ele da esquerda (leste) para a direita;
// de noite, a lua do dia, com a forma de hoje. Ao passar o mouse (ou tocar), um balão conta mais.
// Vale para todas as instâncias: é sempre o céu de BH.
import { alturaDoSol, desenhoDaLua, lua, meiaNoite, nascerEPor } from '../lib/ceu';

const capa = document.querySelector<HTMLElement>('.capa')!;
const astro = document.querySelector<HTMLButtonElement>('#astro')!;
const balao = document.querySelector<HTMLElement>('#balao-do-ceu')!;
const contornoDaLua = astro.querySelector('.de-noite path')!;
const arco = document.querySelector<SVGSVGElement>('#arco-do-ceu');

/**
 * Põe o astro sobre o arco, na fração `f` do caminho (0 no leste, 1 no oeste), e desenha o pedaço
 * já andado. O arco é meia elipse: a altura em `f` é 2√(f(1−f)).
 */
function pintarArco(f: number, poente: boolean) {
  const x = Math.min(Math.max(f, 0), 1);
  const y = 2 * Math.sqrt(x * (1 - x));
  astro.style.setProperty('--x', String(x));
  astro.style.setProperty('--y', String(y));
  if (!arco) return;
  arco.style.removeProperty('display');
  arco.classList.toggle('poente', poente);
  arco.querySelector('.andado')!.setAttribute('d', `M0 100A50 100 0 0 1 ${(100 * x).toFixed(2)} ${(100 - 100 * y).toFixed(2)}`);
}

const DIAS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];
const HORA = 3600e3;

/** Em Brasília: os campos de data e hora. */
function emBrasilia(d: Date) {
  const l = new Date(d.getTime() - 3 * HORA);
  return { dia: l.getUTCDate(), mes: l.getUTCMonth() + 1, semana: l.getUTCDay(), h: l.getUTCHours(), m: l.getUTCMinutes() };
}

/** "2h43" */
function hora(d: Date) {
  const { h, m } = emBrasilia(d);
  return `${h}h${String(m).padStart(2, '0')}`;
}

/** "hoje", "amanhã" ou "quinta, 17/12". */
function dia(d: Date, agora: Date) {
  const dias = Math.round((meiaNoite(d).getTime() - meiaNoite(agora).getTime()) / (24 * HORA));
  if (dias === 0) return 'hoje';
  if (dias === 1) return 'amanhã';
  const { dia: dd, mes, semana } = emBrasilia(d);
  return `${DIAS[semana]}, ${dd}/${mes}`;
}

/** "13h19", ou "25 min" quando falta menos de uma hora. */
function duracao(ms: number) {
  const min = Math.round(ms / 60e3);
  if (min < 60) return `${min} min`;
  return `${Math.floor(min / 60)}h${String(min % 60).padStart(2, '0')}`;
}

let linhas: string[] = [];

// Para ver outra hora: ?ceu=2026-12-13T18:05 (hora de Brasília).
const outraHora = new URLSearchParams(location.search).get('ceu');
const fixa = outraHora ? new Date(`${outraHora}-03:00`) : undefined;

function olhar() {
  const agora = fixa && !Number.isNaN(fixa.getTime()) ? fixa : new Date();
  const altura = alturaDoSol(agora);
  astro.hidden = false;

  if (altura > -2) {
    // Dia: a posição no arco sai da hora (esquerda ao nascer, direita ao pôr).
    const { nascer, por } = nascerEPor(agora);
    const x = (agora.getTime() - nascer.getTime()) / (por.getTime() - nascer.getTime());
    astro.dataset.astro = 'sol';
    pintarArco(x, por.getTime() - agora.getTime() > 0 && por.getTime() - agora.getTime() <= HORA);
    astro.classList.toggle('baixo', x < 0.08 || x > 0.92);

    const ontem = nascerEPor(new Date(agora.getTime() - 24 * HORA));
    const hoje = por.getTime() - nascer.getTime();
    const diferenca = Math.round((hoje - (ontem.por.getTime() - ontem.nascer.getTime())) / 60e3);
    const falta = por.getTime() - agora.getTime();
    const { dia: dd, mes } = emBrasilia(agora);
    linhas = [
      `Sol nasceu às ${hora(nascer)} e se põe às ${hora(por)}`,
      falta > 0 && falta < 3 * HORA ? `Faltam ${duracao(falta)} para o pôr do sol` : '',
      `${duracao(hoje)} de luz hoje, ${diferenca === 0 ? 'o mesmo que ontem' : `${Math.abs(diferenca)} min a ${diferenca > 0 ? 'mais' : 'menos'} que ontem`}`,
      mes === 12 && dd < 21 ? 'O dia mais longo do ano em BH é 21/12' : '',
      mes === 12 && dd === 21 ? 'Hoje é o dia mais longo do ano em BH' : '',
      mes === 6 && dd === 21 ? 'Hoje é o dia mais curto do ano em BH' : '',
      falta > 0 && falta < 2 * HORA
        ? `Dá tempo de ver o pôr do sol ${dd % 2 ? 'da Praça do Papa' : 'na orla da Pampulha'}`
        : '',
    ];
  } else {
    // Noite: a lua de hoje, com a forma que tem no céu.
    const l = lua(agora);
    const luz = Math.round(l.luz * 100);
    const crescendo = l.giro < 0.5;
    // A noite vai do pôr do sol ao nascer seguinte.
    const hoje = nascerEPor(agora);
    const [de, ate] =
      agora < hoje.nascer
        ? [nascerEPor(new Date(agora.getTime() - 24 * HORA)).por, hoje.nascer]
        : [hoje.por, nascerEPor(new Date(agora.getTime() + 24 * HORA)).nascer];
    pintarArco((agora.getTime() - de.getTime()) / (ate.getTime() - de.getTime()), false);
    astro.dataset.astro = 'lua';
    astro.classList.remove('baixo');
    astro.classList.toggle('apagada', l.luz < 0.03);
    contornoDaLua.setAttribute('d', l.luz < 0.03 ? 'M12 3.5a8.5 8.5 0 1 1 0 17a8.5 8.5 0 1 1 0-17Z' : desenhoDaLua(l.giro));
    linhas = [
      `${l.nome} até ${dia(l.ate, agora)}, às ${hora(l.ate)}`,
      `No céu, ${luz}% iluminada, ${crescendo ? 'crescendo' : 'minguando'}`,
      l.fase === 2 ? 'Noite clara: boa para ocupar a praça' : `Próxima lua cheia: ${dia(l.proximaCheia, agora)}, às ${hora(l.proximaCheia)}`,
      l.luz >= 0.03 && l.luz < 0.5 ? 'Aqui no sul, a lua não mente: C de crescente, D de decrescente' : '',
    ];
  }
  linhas = linhas.filter(Boolean);
  astro.setAttribute('aria-label', linhas[0]);
  if (!balao.hidden) mostrar();
}

function mostrar() {
  balao.replaceChildren(
    ...linhas.map((texto, i) => {
      const p = document.createElement(i === 0 ? 'strong' : 'span');
      p.textContent = texto;
      return p;
    }),
  );
  balao.hidden = false;
  // Em cima do astro, sem sair da capa; se não couber em cima, embaixo.
  const c = capa.getBoundingClientRect();
  const a = astro.getBoundingClientRect();
  const largura = balao.offsetWidth;
  const meio = a.left + a.width / 2 - c.left;
  balao.style.left = `${Math.min(Math.max(meio - largura / 2, 8), c.width - largura - 8)}px`;
  const emCima = a.top - c.top - balao.offsetHeight - 10;
  balao.style.top = `${emCima > 8 ? emCima : a.bottom - c.top + 10}px`;
}

function esconder() {
  balao.hidden = true;
}

astro.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && mostrar());
astro.addEventListener('pointerleave', (e) => e.pointerType === 'mouse' && esconder());
astro.addEventListener('blur', esconder);
// No celular não há mouse: o toque abre e fecha. Com o mouse, o clique não fecha o que o mouse abriu.
astro.addEventListener('click', (e) => {
  if ((e as PointerEvent).pointerType === 'mouse') return;
  if (balao.hidden) mostrar();
  else esconder();
});
astro.addEventListener('keydown', (e) => e.key === 'Escape' && esconder());

olhar();
setInterval(olhar, 60 * 1000);
