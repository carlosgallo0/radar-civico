// "Quantos empregos cabem em uma hora": o acesso ao trabalho em cada pedaço de BH. Sai de
// pipeline/empregos.py; as contas, de contaDeEmpregos.ts.
import dados from './empregos.json';
import { forma } from './contaDeEmpregos';

export const { url, ano, total, bh, decis, longe, miolo, bairros, lugares } = dados;
/** Na ordem de pipeline/empregos.py. */
export const MEIOS = [
  { id: 'publico', nome: 'Transporte público', como: 'de transporte público' },
  { id: 'bicicleta', nome: 'Bicicleta', como: 'de bicicleta' },
  { id: 'a_pe', nome: 'A pé', como: 'a pé' },
  { id: 'carro', nome: 'Carro', como: 'de carro' },
];
if (MEIOS.some((m, i) => m.id !== dados.meios[i])) throw new Error('empregos.json: os meios mudaram de ordem');

export const hexagono = forma(dados.hexagono);
export const [maisPobres, maisRicos] = [decis[0], decis[9]];

/** O que o navegador precisa para repintar o mapa. */
export const paraONavegador = {
  total,
  bh,
  decis,
  hexagono,
  meios: MEIOS.map((m) => m.como),
  bairros,
  lugares,
};
