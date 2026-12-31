// "Um dia de BH, de ônibus": quem chega e quem sai de cada pedaço da cidade, hora a hora, e para
// onde cada região vai de manhã. Sai de pipeline/onibus.py; as contas, de contaDeOnibus.ts.
import dados from './onibus.json';
import { horaDe, type Regiao } from './contaDeOnibus';

export const { url, dia, viagens, inicio, lugares } = dados;
export const regioes = dados.regioes as unknown as Regiao[];
export const porHora = dados.por_hora;

/** A hora em que o Centro está mais cheio: é nela que o mapa abre. */
export const pico = dados.miolo.indexOf(Math.max(...dados.miolo));
export const horaDoPico = horaDe(pico, inicio);
export const noPico = dados.miolo[pico];
/** Quantas pessoas enchem um hexágono inteiro. Acima disso ele passa da própria borda. */
export const CHEIO = 3000;

export const [longe, perto] = [regioes[0], regioes.at(-1)!];
export const vezes = Math.round(longe.km / perto.km);
export const contorno = `M${dados.hexagono.map((p) => p.join(' ')).join('L')}Z`;

/** O que o navegador precisa para mover o mapa. */
export const paraONavegador = {
  inicio,
  cheio: CHEIO,
  lugares: lugares.map((l) => ({ regiao: l.regiao, saldo: l.saldo })),
  regioes,
};
