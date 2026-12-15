// O céu da capa: de dia, o sol anda da esquerda (leste) para a direita e sobe e desce com a hora;
// de noite, a lua do dia, com a forma de hoje. Ao passar o mouse (ou tocar), um balão conta mais.
// Vale para todas as instâncias: é sempre o céu de BH.
import { alturaDoSol, desenhoDaLua, lua, meiaNoite, nascerEPor } from '../lib/ceu';

const capa = document.querySelector<HTMLElement>('.capa')!;
const astro = document.querySelector<HTMLButtonElement>('#astro')!;
const balao = document.querySelector<HTMLElement>('#balao-do-ceu')!;
const contornoDaLua = astro.querySelector('.de-noite path')!;
const arco = document.querySelector<HTMLElement>('#arco-do-ceu');

/** O ícone do topo: o astro sobre um arco de meio círculo, na fração `f` do caminho (0 a 1). */
function pintarArco(astroAgora: 'sol' | 'lua', f: number, poente: boolean, titulo: string, giro = 0) {
  if (!arco) return;
  const angulo = Math.PI * (1 - Math.min(Math.max(f, 0), 1));
  const x = 20 + 16 * Math.cos(angulo);
  const y = 19 - 16 * Math.sin(angulo);
  arco.hidden = false;
  arco.dataset.astro = astroAgora;
  arco.classList.toggle('poente', poente);
  arco.title = titulo;
  arco.setAttribute('aria-label', titulo);
  arco.querySelector('.andado')!.setAttribute('d', `M4 19A16 16 0 0 1 ${x.toFixed(2)} ${y.toFixed(2)}`);
  const sol = arco.querySelector('.disco')!;
  sol.setAttribute('cx', x.toFixed(2));
  sol.setAttribute('cy', y.toFixed(2));
  const lua = arco.querySelector('.luazinha')!;
  lua.setAttribute('x', (x - 4).toFixed(2));
  lua.setAttribute('y', (y - 4).toFixed(2));
  lua.querySelector('path')!.setAttribute('d', desenhoDaLua(giro));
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
    // Dia: a posição sai da hora (esquerda ao nascer, direita ao pôr) e da altura do sol.
    const { nascer, por } = nascerEPor(agora);
    const meioDia = new Date((nascer.getTime() + por.getTime()) / 2);
    const pico = Math.sin(Math.max(alturaDoSol(meioDia), 1) * (Math.PI / 180));
    const x = (agora.getTime() - nascer.getTime()) / (por.getTime() - nascer.getTime());
    // A raiz abre as alturas baixas: perto do nascer e do pôr, o sol ainda aparece, raspando a crista.
    const proporcao = Math.sin(altura * (Math.PI / 180)) / pico;
    const y = Math.sign(proporcao) * Math.sqrt(Math.abs(proporcao));
    astro.dataset.astro = 'sol';
    astro.style.setProperty('--x', String(Math.min(Math.max(x, -0.02), 1.02)));
    astro.style.setProperty('--y', String(y));
    astro.classList.toggle('baixo', y < 0.4);

    const ontem = nascerEPor(new Date(agora.getTime() - 24 * HORA));
    const hoje = por.getTime() - nascer.getTime();
    const diferenca = Math.round((hoje - (ontem.por.getTime() - ontem.nascer.getTime())) / 60e3);
    const falta = por.getTime() - agora.getTime();
    const { dia: dd, mes } = emBrasilia(agora);
    pintarArco(
      'sol',
      x,
      falta > 0 && falta <= HORA,
      falta > 0 ? `Sol: nasceu às ${hora(nascer)}, se põe às ${hora(por)}` : `O sol se pôs às ${hora(por)}`,
    );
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
    pintarArco(
      'lua',
      (agora.getTime() - de.getTime()) / (ate.getTime() - de.getTime()),
      false,
      `${l.nome}; o sol nasce às ${hora(ate)}`,
      l.giro,
    );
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
