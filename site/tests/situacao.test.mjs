// A pílula do que aconteceu na pauta: o motivo sai, e nada passa de cinco palavras.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { situacaoCurta } from '../src/lib/situacao.ts';

test('o motivo depois de "devido" sai da pílula', () => {
  assert.equal(
    situacaoCurta(
      'Retirado de pauta devido à apresentação do Requerimento 1013/26 que solicita retirada de tramitação do projeto',
    ),
    'Retirado de pauta',
  );
  assert.equal(
    situacaoCurta(
      'Retirado de pauta devido ao deferimento do Requerimento de Comissão 4333/26 que solicita prorrogação do prazo da comissão',
    ),
    'Retirado de pauta',
  );
});

test('os status de sempre ficam como estão', () => {
  for (const s of [
    'Aprovado',
    'Virou lei',
    'Aprovado o parecer',
    'Aprovada a diligência',
    'Retirado de pauta',
    'Aprovado em 1º turno',
    'Rejeitado em 2º turno',
    'Transferida para a reunião seguinte',
  ]) {
    assert.equal(situacaoCurta(s), s);
  }
});

test('sem motivo, o que passa de cinco palavras fica com quatro', () => {
  assert.equal(situacaoCurta('Na pauta do plenário em 1º turno'), 'Na pauta do plenário');
});
