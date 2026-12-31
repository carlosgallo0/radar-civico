import assert from 'node:assert/strict';
import test from 'node:test';
import { horaDe, paraOndeVao, saldoPorExtenso, tamanho } from '../src/lib/contaDeOnibus.ts';

test('a frase diz os dois destinos mais procurados e quando a viagem fica na região', () => {
  assert.equal(
    paraOndeVao({ nome: 'Barreiro', vao: { Oeste: 20, 'Centro-Sul': 30, Barreiro: 50 } }),
    'De cada 10 viagens da manhã, 5 ficam no Barreiro e 3 vão para a região Centro-Sul.',
  );
  assert.equal(
    paraOndeVao({ nome: 'Norte', vao: { 'Venda Nova': 10, 'Centro-Sul': 85, Norte: 5 } }),
    'De cada 10 viagens da manhã, 9 vão para a região Centro-Sul e 1 vai para Venda Nova.',
  );
});

test('a área do hexágono acompanha as pessoas: quatro vezes mais gente, o dobro do lado', () => {
  assert.equal(tamanho(5000, 5000), 1);
  assert.equal(tamanho(-1250, 5000), 0.5);
  assert.equal(tamanho(0, 5000), 0);
});

test('a hora é a do fim da faixa, e o saldo se lê em palavras', () => {
  assert.equal(horaDe(9, 3), '13h');
  assert.equal(horaDe(20, 3), 'meia-noite');
  assert.equal(saldoPorExtenso(-2123, 3), '2.123 pessoas a menos do que às 3h');
  assert.equal(saldoPorExtenso(1, 3), '1 pessoa a mais do que às 3h');
  assert.equal(saldoPorExtenso(0, 3), 'o mesmo tanto de gente que às 3h');
});
