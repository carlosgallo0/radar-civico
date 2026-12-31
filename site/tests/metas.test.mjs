import assert from 'node:assert/strict';
import { test } from 'node:test';
import { apelido, contar, deCada10, escrever, porArea, porCento } from '../src/lib/contaDeMetas.ts';

const meta = (nome, area, feito, previsto, situacao) => ({ nome, area, feito, previsto, situacao });
const metas = [
  meta('a', 'Saúde', 10, 10, 'cumprida'),
  meta('b', 'Saúde', 5, 10, 'parte'),
  meta('c', 'Moradia e vilas', 0, 10, 'zero'),
  meta('d', 'Saúde', 1, 10, 'parte'),
  meta('e', 'Moradia e vilas', 30, 10, 'cumprida'),
  meta('f', 'Moradia e vilas', 0, 4, 'zero'),
];

test('o placar e as contas de cabeça', () => {
  const p = contar(metas);
  assert.deepEqual(p, { zero: 2, parte: 2, cumprida: 2 });
  assert.equal(porCento(p), 33);
  assert.equal(deCada10({ zero: 46, parte: 143, cumprida: 281 }), 6);
});

test('a área que menos cumpriu vem primeiro, e nela o que menos andou', () => {
  const [pior, outra] = porArea([...metas, meta('g', 'Saúde', 10, 10, 'cumprida')]);
  assert.equal(pior.id, 'moradia-e-vilas');
  assert.deepEqual(pior.metas.map((m) => m.nome), ['c', 'f', 'e']);
  assert.deepEqual(outra.metas.map((m) => m.nome), ['d', 'b', 'a', 'g']);
});

test('o feito e o previsto, do jeito que se lê', () => {
  assert.equal(escrever({ feito: 1447, previsto: 2738 }), '1.447 de 2.738');
  assert.equal(escrever({ feito: 0.31, previsto: 4, por_cento: true }), '0,31% de 4%');
  assert.equal(escrever({ feito: 79034560, previsto: 85000000 }), '79 mi de 85 mi');
});

test('o apelido serve de endereço', () => {
  assert.equal(apelido('Ruas, praças e trânsito'), 'ruas-pracas-e-transito');
});
