import assert from 'node:assert/strict';
import { test } from 'node:test';
import { votacoesPorDia } from '../src/lib/hoje.ts';

const projeto = (data, situacao, resto = {}) => ({ especie: 'projeto', lugar: 'bh', data, situacao, ...resto });

test('conta por dia o que está na pauta e o que já foi votado', () => {
  assert.deepEqual(
    votacoesPorDia([
      projeto('2026-12-14', 'Aprovado em 1º turno'),
      projeto('2026-12-14', 'Rejeitado em 2º turno'),
      projeto('2026-12-15', 'Na pauta do plenário em 1º turno'),
    ]),
    { '2026-12-14': 2, '2026-12-15': 1 },
  );
});

test('adiado e retirado não foram votados; leis e projetos de fora de BH não contam', () => {
  assert.deepEqual(
    votacoesPorDia([
      projeto('2026-12-14', 'Adiado em 1º turno'),
      projeto('2026-12-14', 'Retirado de pauta'),
      projeto('2026-12-14', null, { especie: 'lei' }),
      projeto('2026-12-14', 'Apresentado', { lugar: 'br' }),
    ]),
    {},
  );
});
