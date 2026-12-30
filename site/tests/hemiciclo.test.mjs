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
