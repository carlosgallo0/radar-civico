import assert from 'node:assert/strict';
import test from 'node:test';
import { camadas, degrau, forma, maisPerto, porcento, quantos } from '../src/lib/contaDeEmpregos.ts';

test('o degrau sobe no limite, não depois dele', () => {
  assert.deepEqual([0, 9, 10, 25, 50, 75, 100].map(degrau), [0, 0, 1, 2, 3, 4, 4]);
});

test('o hexágono volta ao começo em traços relativos', () => {
  assert.equal(forma([[2, 0], [1, 2], [-1, 2]]), 'm2 0l-1 2 -2 0z');
});

test('cada lugar cai numa camada só, conforme o meio de transporte', () => {
  const lugares = [
    [1, 2, 0, 5, 80],
    [3, 4, 0, 60, 80],
  ];
  assert.deepEqual(camadas(lugares, 0, 'h'), ['M1 2h', '', '', 'M3 4h', '']);
  assert.deepEqual(camadas(lugares, 1, 'h'), ['', '', '', '', 'M1 2hM3 4h']);
});

test('o toque acha o lugar mais perto e ignora o que caiu fora', () => {
  const lugares = [
    [0, 0, 0],
    [10, 0, 1],
  ];
  assert.equal(maisPerto(lugares, 7, 1, 8), 1);
  assert.equal(maisPerto(lugares, 40, 0, 8), -1);
});

test('número pequeno não vira zero', () => {
  assert.equal(porcento(0.4), '<1%');
  assert.equal(porcento(42.7), '43%');
  assert.equal(quantos(42.7, 720512), '308 mil');
  assert.equal(quantos(0.05, 720512), 'menos de mil');
});
