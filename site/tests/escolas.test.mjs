import assert from 'node:assert/strict';
import test from 'node:test';
import { regua, resumo, situacao } from '../src/lib/contaDeEscolas.ts';

const escola = { nome: 'X', grupo: 'publica', nota: 562, alunos: 131, participacao: 0.64, diferenca: 43, margem: 13 };

test('dentro da margem, a escola está perto do esperado, e não acima ou abaixo', () => {
  assert.equal(situacao({ ...escola, diferenca: 13 }), 'perto do que se espera para a renda dos alunos');
  assert.equal(situacao({ ...escola, diferenca: -13 }), 'perto do que se espera para a renda dos alunos');
  assert.equal(situacao({ ...escola, diferenca: -14 }), '14 pontos abaixo do que se espera para a renda dos alunos');
});

test('federal e militar não têm nota esperada', () => {
  assert.match(situacao({ ...escola, diferenca: undefined }), /regra própria de entrada/);
});

test('o resumo diz a nota, a diferença e quanta gente fez a prova', () => {
  assert.equal(
    resumo(escola),
    'Média de 562: 43 pontos acima do que se espera para a renda dos alunos. São 131 alunos em dois anos; em 2025, 6 de cada 10 do 3º ano fizeram a prova.',
  );
  assert.match(resumo({ ...escola, participacao: 0.97 }), /quase todo o 3º ano fez a prova/);
});

test('a régua leva os extremos às pontas', () => {
  const x = regua(5, 6, 200);
  assert.deepEqual([x(5), x(5.5), x(6)], [0, 100, 200]);
});
