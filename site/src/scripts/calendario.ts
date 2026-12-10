import { pegar } from './dom';

/** "2026-12-11", no fuso de Brasília. Comparar esses textos é comparar datas. */
export const diaDe = (quando: Date) =>
  quando.toLocaleDateString('sv-SE', { timeZone: 'America/Sao_Paulo' });
export const daquiA = (dias: number) => diaDe(new Date(Date.now() + dias * 86_400_000));
/** 0 é domingo. */
export const semanaDe = (dia: string) => new Date(`${dia}T12:00:00Z`).getUTCDay();

const SEMANAS = 5;
const caixa = pegar('#calendario');
const celulas = new Map<string, HTMLButtonElement>();

/** Cinco semanas corridas, a começar do domingo desta. */
export function montarCalendario(aoEscolher: (dia: string) => void) {
  const hoje = diaDe(new Date());
  const inicio = -semanaDe(hoje);
  for (const nome of ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb']) {
    const titulo = document.createElement('span');
    titulo.textContent = nome;
    caixa.append(titulo);
  }
  for (let i = 0; i < SEMANAS * 7; i++) {
    const dia = daquiA(inicio + i);
    const celula = document.createElement('button');
    celula.type = 'button';
    celula.dataset.dia = dia;
    celula.disabled = dia < hoje;
    celula.classList.toggle('hoje', dia === hoje);
    const numero = document.createElement('b');
    const doMes = Number(dia.slice(8));
    const mes = new Intl.DateTimeFormat('pt-BR', { month: 'short', timeZone: 'UTC' });
    numero.textContent =
      doMes === 1 ? `1 ${mes.format(new Date(dia)).replace('.', '')}` : String(doMes);
    celula.append(numero, document.createElement('span'));
    celula.addEventListener('click', () => aoEscolher(dia));
    celulas.set(dia, celula);
    caixa.append(celula);
  }
}

/** `porDia` diz, para cada dia, quantos eventos há de cada tipo. */
export function pintarCalendario(porDia: Map<string, Map<string, number>>, de: string, ate: string) {
  const extenso = new Intl.DateTimeFormat('pt-BR', { day: 'numeric', month: 'long', timeZone: 'UTC' });
  for (const [dia, celula] of celulas) {
    const tipos = porDia.get(dia) ?? new Map<string, number>();
    const total = [...tipos.values()].reduce((a, b) => a + b, 0);
    const pintas = [...tipos].map(([tipo]) => {
      const pinta = document.createElement('i');
      pinta.className = 'pinta';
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
