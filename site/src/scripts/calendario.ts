import { pegar } from './dom';

/** "2026-12-11", no fuso de Brasília. Comparar esses textos é comparar datas. */
export const diaDe = (quando: Date) =>
  quando.toLocaleDateString('sv-SE', { timeZone: 'America/Sao_Paulo' });
export const daquiA = (dias: number) => diaDe(new Date(Date.now() + dias * 86_400_000));
/** 0 é domingo. */
export const semanaDe = (dia: string) => new Date(`${dia}T12:00:00Z`).getUTCDay();

/** De "2026-12-11" a "2026-12-13", os três dias. */
export function diasEntre(de: string, ate: string): string[] {
  const dias: string[] = [];
  for (let t = Date.parse(`${de}T12:00:00Z`); t <= Date.parse(`${ate}T12:00:00Z`); t += 86_400_000) {
    dias.push(new Date(t).toISOString().slice(0, 10));
  }
  return dias;
}

/** Quantos meses dá para avançar: até onde a agenda é coletada. */
const MESES_A_FRENTE = 3;
const caixa = pegar('#calendario');
const antes = pegar<HTMLButtonElement>('#mes-antes');
const depois = pegar<HTMLButtonElement>('#mes-depois');
const celulas = new Map<string, HTMLButtonElement>();

const UTC = { timeZone: 'UTC' } as const;
const mesLongo = new Intl.DateTimeFormat('pt-BR', { ...UTC, month: 'long', year: 'numeric' });
/** A conta é toda em UTC: aqui só interessa o dia, não a hora. */
const texto = (data: Date) => data.toISOString().slice(0, 10);

/** Um mês por vez, em semanas inteiras, com setas para avançar e voltar até hoje. */
export function montarCalendario(aoEscolher: (dia: string) => void, aoVirar: () => void) {
  let mes = 0;
  const virar = (passo: number) => {
    mes += passo;
    desenharMes(mes, aoEscolher);
    aoVirar();
  };
  antes.addEventListener('click', () => virar(-1));
  depois.addEventListener('click', () => virar(1));
  desenharMes(mes, aoEscolher);
}

function desenharMes(mes: number, aoEscolher: (dia: string) => void) {
  const hoje = diaDe(new Date());
  const [a, m] = hoje.split('-').map(Number);
  const primeiro = new Date(Date.UTC(a, m - 1 + mes, 1));
  const ultimo = new Date(Date.UTC(a, m + mes, 0));
  pegar('#mes').textContent = mesLongo.format(primeiro).replace(/^./, (l) => l.toUpperCase());
  antes.disabled = mes === 0;
  depois.disabled = mes === MESES_A_FRENTE;

  celulas.clear();
  const titulos = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'].map((nome) => {
    const titulo = document.createElement('span');
    titulo.textContent = nome;
    return titulo;
  });
  // Do domingo da primeira semana ao sábado da última.
  const vez = new Date(primeiro);
  vez.setUTCDate(1 - primeiro.getUTCDay());
  while (vez <= ultimo || vez.getUTCDay() !== 0) {
    const dia = texto(vez);
    const celula = document.createElement('button');
    celula.type = 'button';
    celula.dataset.dia = dia;
    celula.disabled = dia < hoje;
    celula.classList.toggle('hoje', dia === hoje);
    celula.classList.toggle('fora', vez.getUTCMonth() !== primeiro.getUTCMonth());
    const numero = document.createElement('b');
    numero.textContent = String(vez.getUTCDate());
    celula.append(numero, document.createElement('span'));
    celula.addEventListener('click', () => aoEscolher(dia));
    celulas.set(dia, celula);
    vez.setUTCDate(vez.getUTCDate() + 1);
  }
  caixa.replaceChildren(...titulos, ...celulas.values());
}

/** `porDia` diz, para cada dia, quantos eventos há de cada tipo. */
export function pintarCalendario(porDia: Map<string, Map<string, number>>, de: string, ate: string) {
  const extenso = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', timeZone: 'UTC' });
  for (const [dia, celula] of celulas) {
    const tipos = porDia.get(dia) ?? new Map<string, number>();
    const total = [...tipos.values()].reduce((a, b) => a + b, 0);
    // Uma marquinha por tipo; a do tipo que mais aparece vem primeiro e é mais larga.
    const pintas = [...tipos]
      .sort((a, b) => b[1] - a[1])
      .map(([tipo], i) => {
        const pinta = document.createElement('i');
        pinta.className = i === 0 ? 'pinta domina' : 'pinta';
        pinta.dataset.categoria = tipo;
        return pinta;
      });
    pegar('span', celula).replaceChildren(...pintas);
    const rotulo = `${extenso.format(new Date(dia))}: ${total} ${total === 1 ? 'evento' : 'eventos'}`;
    celula.title = rotulo;
    celula.setAttribute('aria-label', rotulo);
    celula.setAttribute('aria-pressed', String(ate !== '9999' && dia >= de && dia <= ate));
  }
}

export function acender(dia: string | undefined) {
  for (const [d, celula] of celulas) celula.classList.toggle('aceso', d === dia);
}
export const diasDoCalendario = () => [...celulas.keys()];
