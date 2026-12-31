import assert from 'node:assert/strict';
import { test } from 'node:test';
import { daDistancia, daMeta, doBrasil, doPreco, noTempo } from '../src/lib/juizo.ts';

const s = String;
const serie = (...pares) => pares.map(([ano, valor]) => ({ ano, valor }));

test('compara com 2019, e não com o pico nem com a pandemia', () => {
  const j = noTempo(serie([2013, 736], [2019, 352], [2021, 272], [2025, 305]), 'menos', s);
  assert.equal(j.palavra, 'Melhorou');
  assert.equal(j.sinal, '↓');
  assert.match(j.porque, /352 em 2019/);
});

test('mudança de menos de 5% é parado, para um lado ou para o outro', () => {
  assert.equal(noTempo(serie([2019, 100], [2025, 104]), 'menos', s).palavra, 'Parado');
  assert.equal(noTempo(serie([2019, 100], [2025, 96]), 'menos', s).palavra, 'Parado');
  assert.equal(noTempo(serie([2019, 100], [2025, 106]), 'menos', s).palavra, 'Piorou');
});

test('sem 2019, vale o ano medido mais perto; com um ano só, não há sinal', () => {
  assert.match(noTempo(serie([2016, 1], [2018, 2], [2023, 3]), 'mais', s).porque, /2 em 2018/);
  assert.equal(noTempo(serie([2025, 3]), 'mais', s), null);
});

test('meta, lei, Brasil, preço e distância', () => {
  assert.equal(daMeta(92, 90, 'mais', s).tom, 'bom');
  assert.equal(daMeta(37, 25, 'menos', s).palavra, 'Fora da meta');
  assert.equal(daMeta(1.3, 120, 'menos', s, true).palavra, 'Dentro da lei');
  assert.equal(doBrasil(18.2, 12.2, 'menos', s).tom, 'alerta');
  assert.equal(doBrasil(20.2, 27.3, 'menos', s).tom, 'bom');
  assert.equal(doPreco(6.1, 5.2, s).tom, 'ruim');
  assert.equal(daDistancia(75, 100, s).palavra, 'Desigual');
  assert.equal(daDistancia(90, 100, s), null);
});
