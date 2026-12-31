// O mapa de votos de BH (lib/eleicoes.ts) com os arquivos publicados. Os números de controle do
// dossiê (docs/modulo_camara_votos.md, seção 5.3) já são conferidos no Python; aqui, que o site
// conta igual e mostra o empate como empate.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  areaEmPixels, caminho, cidade, circulos, degrauDaFatia, ler, liderancas, maisVotadosPorCelula,
  mediana, nomeProprio, projecao,
} from '../src/lib/eleicoes.ts';

const { celulas, votos } = ler('bh-2024-vereador');
const cs = cidade(celulas, votos);

test('436 células, com os votos que o pipeline somou', () => {
  assert.equal(cs.length, 436);
  assert.equal(cs.reduce((t, c) => t + c.validos, 0), 1_207_970);
  assert.equal(cs.reduce((t, c) => t + c.eleitores, 0), 1_992_984);
});

test('o partido à frente em cada célula, com o empate à parte', () => {
  const { partidos, empates } = liderancas(cs);
  assert.deepEqual(partidos.slice(0, 3), [
    { sigla: 'PL', celulas: 168 },
    { sigla: 'PSD', celulas: 39 },
    { sigla: 'Novo', celulas: 29 },
  ]);
  assert.deepEqual(
    empates.map((c) => [c.id, c.lideres]),
    [[81, ['PL', 'PSD']]],
  );
  assert.equal(partidos.reduce((t, p) => t + p.celulas, 0) + empates.length, 436);
});

test('a fatia mediana do partido à frente é a do pipeline (17,8%)', () => {
  const m = mediana(cs.map((c) => c.fatia));
  assert.equal(Math.round(m * 1000) / 10, 17.8);
  assert.equal(Math.round(m * 1000) / 10, votos.resumo.fatia_mediana_do_lider);
  assert.equal(degrauDaFatia(0.1), 0);
  assert.equal(degrauDaFatia(0.59), 4);
});

test('os mais votados de cada célula somam o que o candidato teve na cidade', () => {
  const top = maisVotadosPorCelula(votos, 436, 5);
  assert.ok(top.every((l) => l.length === 5 && l[0][1] >= l[4][1]));
  const pablo = Object.entries(votos.candidatos).find(([, c]) => c.nome === 'PABLO ALMEIDA');
  assert.equal(pablo[1].votos.reduce((t, [, q]) => t + q, 0), 39_960);
});

test('o desenho cabe na caixa e os círculos não se encostam', () => {
  const proj = projecao(celulas, 600);
  assert.ok(proj.altura > 400 && proj.altura < 900);
  for (const c of celulas.slice(0, 20)) assert.match(caminho(c, proj), /^M[\d.]+,[\d.]+L/);
  const area = celulas.reduce((t, c) => t + areaEmPixels(c, proj), 0);
  assert.ok(Math.abs(area - 600 * proj.altura) < 600 * proj.altura);
  const bolas = circulos(cs, proj, area);
  let encostam = 0;
  for (let i = 0; i < bolas.length; i++)
    for (let j = i + 1; j < bolas.length; j++) {
      const d = Math.hypot(bolas[i].x - bolas[j].x, bolas[i].y - bolas[j].y);
      if (d < bolas[i].r + bolas[j].r - 0.5) encostam++;
    }
  assert.equal(encostam, 0);
});

test('nomes do TSE com caixa de gente', () => {
  assert.equal(nomeProprio('ESCOLA ESTADUAL DOM PEDRO II'), 'Escola Estadual Dom Pedro II');
  assert.equal(nomeProprio('SANTO ANTÔNIO'), 'Santo Antônio');
  assert.equal(nomeProprio('CENTRO DE EDUCAÇÃO DA CRIANÇA'), 'Centro de Educação da Criança');
});
