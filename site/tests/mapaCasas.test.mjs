// node --test (Node 24 lê o .ts direto). As contas do mapa da gaveta Casas.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  A_PE,
  RAIO_A_PE,
  arranjar,
  colocarNomes,
  dentro,
  distanciaDaAvenida,
  enquadrar,
  marcaDa,
  minutosAPe,
  nomeDoDia,
  semAcento,
  textoDaAgenda,
  utmDe,
  prender,
  zoomEm,
  calorDasRegioes,
  numeroCurto,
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

test('o enquadramento: tudo cabe, com margem, na proporção do quadro', () => {
  assert.deepEqual(enquadrar([], 560, 460), [0, 0, 560, 460]);
  const pontos = [[300, 220], [360, 310]];
  const [x, y, w, h] = enquadrar(pontos, 560, 460);
  assert.ok(Math.abs(w / h - 560 / 460) < 1e-9);
  const zoom = 560 / w;
  for (const [px, py] of pontos) {
    assert.ok((px - x) * zoom >= 39.9 && (x + w - px) * zoom >= 39.9);
    assert.ok((py - y) * zoom >= 39.9 && (y + h - py) * zoom >= 39.9);
  }
  // Uma casa só não vira um zoom sem fim; pontos nas pontas da cidade não a encolhem.
  assert.equal(enquadrar([[300, 220]], 560, 460)[2], 70);
  assert.equal(enquadrar([[0, 0], [560, 460]], 560, 460)[2], 560);
});

test('somar uma região longe abre o quadro; somar uma de dentro não muda nada', () => {
  const centro = [[300, 220], [360, 310]];
  assert.ok(enquadrar([...centro, [220, 100]], 560, 460)[2] > enquadrar(centro, 560, 460)[2]);
  assert.deepEqual(enquadrar([...centro, [320, 250]], 560, 460), enquadrar(centro, 560, 460));
});

test('os nomes procuram um lado livre, sem passar por cima de casa nem de outro nome', () => {
  const praca = { nome: 'Praça Sete', x: 200, y: 200 };
  assert.deepEqual(colocarNomes([praca], [], [], 560, 460)[0], { dx: 5, dy: 3, ancora: 'start', fio: undefined });
  // Uma casa à direita: o nome vai para a esquerda.
  assert.equal(colocarNomes([praca], [{ x: 225, y: 200, r: 10 }], [], 560, 460)[0].ancora, 'end');
  // Uma casa em cima da praça: mais longe, com a linha. Sem lugar nenhum, sem nome.
  assert.ok(colocarNomes([praca], [{ x: 200, y: 200, r: 12 }], [], 560, 460)[0].fio);
  assert.equal(colocarNomes([praca], [{ x: 200, y: 200, r: 90 }], [], 560, 460)[0], null);
  const [a, b] = colocarNomes([praca, praca], [], [], 560, 460);
  assert.notDeepEqual(a, b);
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

test('zoomEm: o ponto debaixo do mouse fica parado na tela', () => {
  const q = zoomEm([0, 0, 560, 460], 2, [140, 115], 560, 460);
  assert.deepEqual(q, [70, 57.5, 280, 230]);
  // O ponto (140, 115) estava a 1/4 do quadro, e continua a 1/4.
  assert.equal((140 - q[0]) / q[2], 0.25);
});

test('zoomEm e prender: de 1 a 8 vezes, sem sair da cidade', () => {
  assert.deepEqual(zoomEm([0, 0, 560, 460], 0.5, [280, 230], 560, 460), [0, 0, 560, 460]);
  assert.equal(zoomEm([0, 0, 70, 57.5], 4, [0, 0], 560, 460)[2], 70);
  // Arrastado para fora, o quadro volta para dentro.
  assert.deepEqual(prender([-50, 500, 280, 230], 560, 460), [0, 230, 280, 230]);
});

test('calorDasRegioes: programas por 100 mil moradores, a parte grátis e a cor em logaritmo', () => {
  const calor = calorDasRegioes(
    { Hipercentro: [30, 12], Leste: [20, 20], Norte: [2, 0] },
    { Hipercentro: 20000, Leste: 200000, Norte: 200000, 'Venda Nova': 250000 },
  );
  assert.equal(calor.Hipercentro.porCemMil, 150);
  assert.equal(calor.Leste.porCemMil, 10);
  assert.equal(calor.Hipercentro.parteGratis, 0.4);
  assert.equal(calor.Leste.parteGratis, 1);
  // A maior fica no topo, a menor com programa no começo da escala, e quem não tem nada, sem cor.
  assert.equal(calor.Hipercentro.calor, 1);
  assert.equal(calor.Norte.calor, 0.15);
  assert.equal(calor['Venda Nova'].calor, 0);
  // Em logaritmo: 10 fica bem mais perto de 150 do que numa escala reta (onde seria 0,2): 0,54.
  assert.ok(Math.abs(calor.Leste.calor - 0.54) < 0.01);
});

test('numeroCurto: uma casa decimal só abaixo de 10', () => {
  assert.equal(numeroCurto(0.34), '0,3');
  assert.equal(numeroCurto(7.26), '7,3');
  assert.equal(numeroCurto(121.8), '122');
});
