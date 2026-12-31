import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  emDez,
  mediaDasRegionais,
  mesPorExtenso,
  parte,
  resumoDaRegional,
} from '../src/lib/contaDeReclamacoes.ts';

const regionais = {
  Norte: { total: 1000, temas: { consultas: 300, escolas: 150, barulho: 40, animais: null, outros: 510 } },
  Sul: { total: 3000, temas: { consultas: 900, escolas: 150, barulho: 20, outros: 1930 } },
};

test('quantas de cada 10', () => {
  const d = { total: 100, temas: { consultas: { total: 20 }, posto: { total: 13 }, lixo: { total: 67 } } };
  assert.equal(emDez(d, ['consultas', 'posto', 'nao-existe']), 3);
});

test('mês por extenso', () => {
  assert.equal(mesPorExtenso('2026-03'), 'março de 2026');
});

test('a média pesa pelo tamanho de cada regional', () => {
  const m = mediaDasRegionais(regionais);
  assert.equal(m.consultas, 30);
  assert.equal(m.escolas, 7.5);
});

test('contagem escondida não vira zero', () => {
  assert.equal(parte(null, 100), null);
  assert.equal(parte(0, 100), 0);
});

test('o resumo diz o mais comum e o que passa da média, sem "outros" nem número pequeno', () => {
  const r = resumoDaRegional(regionais, 'Norte');
  assert.deepEqual(r, { tema: 'consultas', parte: 30, acima: ['escolas'] });
  assert.deepEqual(resumoDaRegional(regionais, 'Sul').acima, []);
});
