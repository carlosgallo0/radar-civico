// A classificação dos partidos tem de bater com a tabela 1 de Bolognesi, Ribeiro e Codato (2026).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { CAMPOS, COR_DO_CAMPO, NOTAS, SEM_NOTA, campoDe, categoriaDe, nomeDoCampo } from '../src/lib/ideologia.ts';

// A coluna "Ideologia 2026" da tabela, como os autores escreveram.
const DA_TABELA = {
  'extrema-esquerda': ['PSTU', 'PCB', 'UP', 'PCO', 'PSOL'],
  esquerda: ['PCdoB', 'PT'],
  'centro-esquerda': ['Rede', 'PSB', 'PDT', 'PV'],
  'centro-direita': ['Cidadania', 'Solidariedade', 'MDB', 'Avante', 'PSDB', 'PSD'],
  direita: ['Mobiliza', 'Agir', 'Podemos', 'Democrata', 'PRTB', 'PP', 'DC', 'União', 'PRD', 'Republicanos'],
  'extrema-direita': ['Novo', 'Missão', 'PL'],
};

test('os cortes dão a mesma categoria que os autores deram', () => {
  for (const [categoria, siglas] of Object.entries(DA_TABELA))
    for (const s of siglas) assert.equal(categoriaDe(NOTAS[s]), categoria, s);
  assert.equal(Object.values(DA_TABELA).flat().length, Object.keys(NOTAS).length);
});

test('todo partido de docs/partidos.yaml tem nota, menos os que os autores não avaliaram', () => {
  const yaml = readFileSync(new URL('../../docs/partidos.yaml', import.meta.url), 'utf-8');
  const siglas = [...yaml.matchAll(/\{\s*sigla:\s*([^,}]+)/g)].map((m) => m[1].trim());
  assert.ok(siglas.length > 20);
  for (const s of siglas) assert.ok(NOTAS[s] !== undefined || SEM_NOTA.includes(s), `${s} sem nota`);
  for (const s of SEM_NOTA) assert.equal(NOTAS[s], undefined, `${s} tem nota e não precisa de exceção`);
});

test('três campos, nas pontas certas', () => {
  assert.equal(campoDe('PSOL'), 'esquerda');
  assert.equal(campoDe('PDT'), 'esquerda');
  assert.equal(campoDe('PSD'), 'centro');
  assert.equal(campoDe('Mobiliza'), 'direita');
  assert.equal(campoDe('PL'), 'direita');
  assert.equal(campoDe('Sem partido'), null);
  assert.equal(campoDe(null), null);
});

test('os três campos se chamam esquerda, centro e direita', () => {
  assert.deepEqual(CAMPOS.map((c) => nomeDoCampo(c)), ['Esquerda', 'Centro', 'Direita']);
});

const luz = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const f = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
};
const contraste = (a, b) => {
  const [x, y] = [luz(a), luz(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
};

test('o texto em cima da cor de cada campo se lê', () => {
  for (const c of CAMPOS) {
    const { cor, cor_texto } = COR_DO_CAMPO[c];
    assert.ok(contraste(cor, cor_texto) >= 4.5, `${c}: ${contraste(cor, cor_texto).toFixed(2)}`);
  }
});
