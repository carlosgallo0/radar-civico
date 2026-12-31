import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  acharBairro,
  comparar,
  contarObras,
  degraus,
  escrever,
  lugar,
  placar,
  situacao,
} from '../src/lib/noTerritorio.ts';

const base = { id: 'x', epico: 'e', casas: 1, antesDo: '', depoisDo: '%', bh: 10 };
const mortes = { ...base, melhor: 'baixo', valores: { A: 5, B: 10.3, C: 20, D: 12 } };

test('o lado bom depende do número', () => {
  assert.equal(situacao(mortes, 5), 'melhor');
  assert.equal(situacao(mortes, 20), 'pior');
  assert.equal(situacao(mortes, 10.3), 'igual');
  assert.equal(situacao({ ...mortes, melhor: 'alto' }, 20), 'melhor');
  assert.equal(situacao({ ...mortes, melhor: undefined }, 20), 'acima');
});

test('o lugar na fila conta da ponta mais perto', () => {
  assert.equal(lugar(mortes, 20), 'o mais alto');
  assert.equal(lugar(mortes, 12), 'o 2º mais alto');
  assert.equal(lugar(mortes, 5), 'o mais baixo');
  assert.equal(lugar({ ...base, valores: { A: 0, B: 0, C: 3 } }, 0), 'um dos 2 mais baixos');
});

test('a frase traz a cidade, o lugar e o antes', () => {
  const n = { ...mortes, antes: { quando: 'Em 2010', bh: 12, valores: { C: 30 } } };
  assert.deepEqual(comparar(n, 'C'), [
    'Pior que a cidade',
    ', que tem 10,0%. É o mais alto entre 4 territórios. Em 2010, era 30,0%.',
  ]);
  assert.equal(comparar(n, 'Z')[0], '');
  assert.equal(escrever({ ...base, casas: 0, antesDo: 'R$ ', depoisDo: '' }, 13810), 'R$ 13.810');
});

test('o placar ignora o que não julga e o que falta', () => {
  assert.deepEqual(placar([mortes, { ...mortes, melhor: undefined }, { ...mortes, valores: {} }], 'C'), {
    melhor: 0,
    pior: 1,
    igual: 0,
  });
});

test('os degraus cobrem todos, sem grupo vazio, mesmo com muitos zeros', () => {
  for (const valores of [
    Array.from({ length: 40 }, (_, i) => i),
    [...Array(25).fill(0), 1, 2, 3, 4, 5, 6, 7],
    Array(10).fill(3),
  ]) {
    const n = { ...base, valores: Object.fromEntries(valores.map((v, i) => [i, v])) };
    const d = degraus(n);
    assert.ok(d.grupos.length >= 1 && d.grupos.length <= 5);
    for (const v of valores) {
      const g = d.grupos[d.de(v)];
      assert.ok(v >= g.de && v <= g.ate, `${v} fora de ${g.de} a ${g.ate}`);
    }
  }
});

test('as obras juntam os temas repetidos', () => {
  const o = {
    bh: { em_obra: 60, paradas: 56 },
    territorios: { A: { em_obra: ['Saúde'], paradas: ['Lazer', 'Outros', 'Outros'] } },
  };
  assert.equal(contarObras(o, 'A').valor, '1 e 3');
  assert.match(contarObras(o, 'A').detalhe, /^Em andamento: saúde\. Paradas: outros \(2\) e lazer\./);
  assert.equal(contarObras(o, 'B').valor, 'Nenhuma');
});

test('o bairro sai sem acento e pelo começo, se for só um', () => {
  const bairros = ['São Pedro', 'São Paulo', 'Taquaril'];
  assert.equal(acharBairro(bairros, 'sao pedro '), 'São Pedro');
  assert.equal(acharBairro(bairros, 'taq'), 'Taquaril');
  assert.equal(acharBairro(bairros, 'são p'), undefined);
  assert.equal(acharBairro(bairros, ''), undefined);
});
