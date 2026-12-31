// node --test (Node 24 lê o .ts direto). Roda no workflow do site, antes da montagem.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { hemiciclo, raioDaCadeira } from '../src/lib/hemiciclo.ts';

for (const n of [41, 77, 81, 513]) {
  test(`${n} cadeiras, sem sobra nem cadeira repetida`, () => {
    const cadeiras = hemiciclo(n);
    assert.equal(cadeiras.length, n);
    assert.deepEqual(
      cadeiras.map((c) => c.i),
      [...Array(n).keys()],
    );
    const lugares = new Set(cadeiras.map((c) => `${c.x.toFixed(6)} ${c.y.toFixed(6)}`));
    assert.equal(lugares.size, n);
  });

  test(`${n} cadeiras, da esquerda para a direita e sem encostar`, () => {
    const cadeiras = hemiciclo(n);
    for (let i = 1; i < n; i++) assert.ok(cadeiras[i].ang <= cadeiras[i - 1].ang);
    for (const c of cadeiras) assert.ok(c.y <= 1e-9 && Math.hypot(c.x, c.y) <= 1 + 1e-9);
    const r = raioDaCadeira(cadeiras);
    assert.ok(r > 0);
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const d = Math.hypot(cadeiras[i].x - cadeiras[j].x, cadeiras[i].y - cadeiras[j].y);
        assert.ok(d >= 2 * r, `cadeiras ${i} e ${j} se encostam`);
      }
    }
  });
}

test('41 cadeiras: a do meio fica no alto, a 21ª da esquerda', () => {
  const cadeiras = hemiciclo(41);
  const meio = cadeiras.filter((c) => Math.abs(c.x) < 1e-9);
  assert.ok(meio.length >= 1);
  assert.ok(meio.some((c) => c.i === 20));
});

test('pilhas: coluna mais larga quando a mais alta não cabe', async () => {
  const { arrumarPilhas } = await import('../src/lib/hemiciclo.ts');
  // A Câmara dos Deputados por partido: 21 colunas, até 18 mulheres e 79 homens.
  const camara = arrumarPilhas([{ acima: 18, abaixo: 79 }], { larguraDaColuna: 30, altura: 218, passoMaximo: 14 });
  assert.equal(camara.largura, 4);
  assert.ok(camara.passo > 6 && camara.passo < 7);
  // Uma casa pequena fica com uma bolinha de largura e o passo das cadeiras.
  const pequena = arrumarPilhas([{ acima: 3, abaixo: 8 }], { larguraDaColuna: 40, altura: 218, passoMaximo: 14 });
  assert.deepEqual([pequena.largura, pequena.passo], [1, 14]);
});

test('pilhas: cada linha centrada na coluna', async () => {
  const { lugarNaPilha } = await import('../src/lib/hemiciclo.ts');
  // 6 bolinhas em linhas de 4: a primeira linha com 4, a segunda com 2, as duas no meio.
  assert.deepEqual(
    [0, 3, 4, 5].map((k) => lugarNaPilha(k, 6, 4)),
    [
      { linha: 0, deslocamento: -1.5 },
      { linha: 0, deslocamento: 1.5 },
      { linha: 1, deslocamento: -0.5 },
      { linha: 1, deslocamento: 0.5 },
    ],
  );
});
