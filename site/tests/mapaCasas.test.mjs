// node --test (Node 24 lê o .ts direto). O arranjo das casas no mapa da gaveta Onde.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  A_PE,
  RAIO_A_PE,
  arranjar,
  dentro,
  distanciaDaAvenida,
  marcaDa,
  minutosAPe,
  nomeDoDia,
  semAcento,
  textoDaAgenda,
  utmDe,
} from '../src/lib/mapaCasas.ts';

const QUADRADO = [
  [180, 130],
  [380, 130],
  [380, 330],
  [180, 330],
];
const CENTRO = [280, 230];
const arranja = (itens) => arranjar(itens, QUADRADO, CENTRO, 560, 460);

test('o tamanho segue a agenda: sigla, ícone, ponto e link', () => {
  assert.deepEqual(marcaDa(40, 'ST'), { marca: 'sigla', r: 19 });
  assert.deepEqual(marcaDa(1, 'IP'), { marca: 'sigla', r: 13 });
  assert.deepEqual(marcaDa(3), { marca: 'icone', r: 8 });
  assert.deepEqual(marcaDa(2), { marca: 'ponto', r: 4 });
  assert.deepEqual(marcaDa(0), { marca: 'link', r: 3 });
});

test('dentro e distância da avenida', () => {
  assert.ok(dentro(CENTRO, QUADRADO));
  assert.ok(!dentro([400, 230], QUADRADO));
  assert.equal(distanciaDaAvenida([200, 230], QUADRADO), 20);
});

test('casa sozinha fica no lugar, sem linha', () => {
  const [casa] = arranja([{ nome: 'A', x0: 250, y0: 200, r: 10, dentro: true }]);
  assert.deepEqual([casa.x, casa.y, casa.guia], [250, 200, false]);
});

test('casas no mesmo endereço se afastam, ficam dentro e ganham linha', () => {
  const itens = ['A', 'B', 'C'].map((nome) => ({ nome, x0: 280, y0: 230, r: 12, dentro: true }));
  const arranjadas = arranja(itens);
  for (let i = 0; i < arranjadas.length; i++) {
    for (let j = i + 1; j < arranjadas.length; j++) {
      const d = Math.hypot(arranjadas[i].x - arranjadas[j].x, arranjadas[i].y - arranjadas[j].y);
      assert.ok(d >= 24, `${arranjadas[i].nome} e ${arranjadas[j].nome} a ${d}`);
    }
    assert.ok(dentro([arranjadas[i].x, arranjadas[i].y], QUADRADO));
  }
  assert.ok(arranjadas.some((c) => c.guia));
  // Sem sorteio: o mesmo pedido, o mesmo desenho.
  assert.deepEqual(arranja(itens), arranjadas);
});

test('a maior se mexe menos', () => {
  const [grande, pequena] = arranja([
    { nome: 'Grande', x0: 280, y0: 230, r: 18, dentro: true },
    { nome: 'Pequena', x0: 285, y0: 230, r: 4, dentro: true },
  ]);
  assert.ok(Math.hypot(grande.x - 280, grande.y - 230) < Math.hypot(pequena.x - 285, pequena.y - 230));
});

test('casa de fora não fica em cima da avenida nem a atravessa', () => {
  const [casa] = arranja([{ nome: 'Santa Tereza', x0: 384, y0: 230, r: 14, dentro: false }]);
  assert.ok(!dentro([casa.x, casa.y], QUADRADO));
  assert.ok(distanciaDaAvenida([casa.x, casa.y], QUADRADO) >= 14 * 0.8);
  assert.ok(casa.guia);
});

test('ninguém sai do quadro', () => {
  const itens = Array.from({ length: 12 }, (_, i) => ({ nome: `${i}`, x0: 555, y0: 455, r: 8, dentro: false }));
  for (const c of arranja(itens)) {
    assert.ok(c.x >= c.r && c.x <= 560 - c.r && c.y >= c.r && c.y <= 460 - c.r, `${c.nome}: ${c.x}, ${c.y}`);
  }
});

test('o balão conta o que passa pelos filtros e o que é hoje', () => {
  assert.equal(textoDaAgenda(16, 16, 0), '16 programas');
  assert.equal(textoDaAgenda(1, 1, 1), '1 programa · 1 hoje');
  assert.equal(textoDaAgenda(16, 4, 2), '4 de 16 programas com os filtros · 2 hoje');
  assert.equal(textoDaAgenda(8, 0, 0), 'Nada com os filtros de agora');
  // Os filmes das salas de rua somam ao que passa: não se diz "50 de 40".
  assert.equal(textoDaAgenda(40, 52, 3), '40 programas · 3 hoje');
  assert.equal(textoDaAgenda(0, 1, 0), 'Programação no site da casa');
});

test('o balão diz o dia escolhido na régua, não só hoje', () => {
  assert.equal(textoDaAgenda(5, 5, 2, 'no sábado'), '5 programas · 2 no sábado');
});

test('nomeDoDia: hoje, amanhã e os outros dias com artigo e data', () => {
  const [hoje, amanha] = ['2026-12-31', '2027-01-01'];
  assert.deepEqual(nomeDoDia(hoje, hoje, amanha), { curto: 'Hoje', semData: 'hoje', comData: 'hoje' });
  assert.equal(nomeDoDia(amanha, hoje, amanha).curto, 'Amanhã');
  assert.deepEqual(nomeDoDia('2027-01-02', hoje, amanha), {
    curto: 'sáb 2',
    semData: 'no sábado',
    comData: 'no sábado, 2/1',
  });
  assert.equal(nomeDoDia('2027-01-04', hoje, amanha).comData, 'na segunda, 4/1');
});

test('utmDe: o GPS da Praça Sete cai a poucos metros do ponto do BHMap', () => {
  // O meio da Praça Sete na camada PRACA do BHMap, em UTM 23 S: 611087, 7797129.
  const [leste, norte] = utmDe(-19.91906, -43.93857);
  assert.ok(Math.hypot(leste - 611087, norte - 7797129) < 20);
});

test('15 minutos a pé: 80 m por minuto, ruas 30% mais longas que a linha reta', () => {
  assert.equal(minutosAPe(RAIO_A_PE), A_PE.minutos);
  assert.equal(minutosAPe(0), 1);
  assert.equal(minutosAPe(1000), 16);
  assert.equal(semAcento(' Santa Inês '), 'santa ines');
});
