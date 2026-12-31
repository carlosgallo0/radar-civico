import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  daDistancia,
  daMeta,
  doBrasil,
  doPreco,
  fimDoPeriodo,
  maisGrave,
  maisNovas,
  mudou,
  noTempo,
} from '../src/lib/juizo.ts';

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

test('o épico abre com o que piorou, depois com o que preocupa, depois com o primeiro da fila', () => {
  const tons = { a: 'bom', b: 'alerta', c: 'ruim', d: 'ruim' };
  const tomDe = (x) => tons[x];
  assert.equal(maisGrave(['a', 'b', 'c', 'd'], tomDe), 'c');
  assert.equal(maisGrave(['a', 'b'], tomDe), 'b');
  assert.equal(maisGrave(['a', 'sem sinal'], tomDe), 'a');
  assert.equal(maisGrave([], tomDe), undefined);
});

test('mudou só a partir de 5%, e a cor depende de subir ser bom ou ruim', () => {
  assert.deepEqual(mudou(5.22, 4.69, 'menos'), { tom: 'ruim', seta: '↑' });
  assert.deepEqual(mudou(81.3, 47.7, 'mais'), { tom: 'bom', seta: '↑' });
  assert.deepEqual(mudou(31, 39), { tom: 'neutro', seta: '↓' });
  assert.equal(mudou(263, 266, 'menos'), null);
  assert.equal(mudou(1, 0), null);
});

test('o período vira a data do seu último dia', () => {
  assert.equal(fimDoPeriodo('2026-12-28'), '2026-12-28');
  assert.equal(fimDoPeriodo('novembro 2026'), '2026-11-30');
  assert.equal(fimDoPeriodo('3º trimestre 2026'), '2026-09-30');
  assert.equal(fimDoPeriodo('2025'), '2025-12-31');
  assert.equal(fimDoPeriodo('sem data na fonte'), null);
});

test('o que mudou traz um de cada épico antes de repetir, e o mais novo primeiro', () => {
  const m = (id, epico, dia) => ({ id, epico, dia });
  const lista = [
    m('velho', 'b', '2026-10-31'),
    m('a2', 'a', '2026-11-30'),
    m('a1', 'a', '2026-12-28'),
    m('a3', 'a', '2026-11-01'),
  ];
  assert.deepEqual(maisNovas(lista, 2).map((x) => x.id), ['a1', 'velho']);
  assert.deepEqual(maisNovas(lista, 3).map((x) => x.id), ['a1', 'a2', 'velho']);
});
