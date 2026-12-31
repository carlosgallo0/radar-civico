// O modo Candidato do mapa de votos (lib/votosDoCandidato.ts) com os votos publicados de BH, 2024.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ler, nomeProprio } from '../src/lib/eleicoes.ts';
import {
  buscar, compactar, concentracao, cortes, degrau, fatias, maisFortes, porCelula, rotulos,
} from '../src/lib/votosDoCandidato.ts';
import * as regiao from '../src/lib/votosDoCandidato.ts';

const { celulas, votos } = ler('bh-2024-vereador');
const n = celulas.length;
const lista = [
  ...Object.entries(votos.partidos).map(([sigla, v]) => ({
    id: sigla, tipo: 'partido', nome: sigla, partido: sigla,
    total: v.reduce((t, [, q]) => t + q, 0), v: compactar(v),
  })),
  ...Object.values(votos.candidatos).map((c) => ({
    id: c.numero, tipo: 'candidato', nome: nomeProprio(c.nome), partido: c.partido, situacao: c.situacao,
    total: c.votos.reduce((t, [, q]) => t + q, 0), v: compactar(c.votos),
  })),
];
const pablo = lista.find((x) => x.nome === 'Pablo Almeida');

test('os pares compactados voltam aos votos de cada célula', () => {
  const d = porCelula(pablo.v, n);
  assert.equal(d.length, 436);
  assert.equal(d.reduce((t, q) => t + q, 0), 39_960);
  const original = Object.values(votos.candidatos).find((c) => c.numero === pablo.id).votos;
  for (const [c, q] of original) assert.equal(d[c], q);
});

test('a escala: cortes crescentes, cinco degraus, e o zero à parte', () => {
  const fs = fatias(porCelula(pablo.v, n), votos.validos);
  const cs = cortes(fs);
  assert.equal(cs.length, 4);
  for (let i = 1; i < cs.length; i++) assert.ok(cs[i] > cs[i - 1]);
  assert.equal(degrau(0, cs), -1);
  assert.equal(degrau(cs[0] / 2, cs), 0);
  assert.equal(degrau(cs[3] * 2, cs), 4);
  assert.equal(rotulos(cs).length, 5);
  assert.match(rotulos(cs)[0], /^até \d+(,\d+)?%$/);
  // Poucos degraus em alguém com quase nenhum voto, mas nunca dois iguais.
  const pequeno = lista.find((x) => x.total === 1);
  const cp = cortes(fatias(porCelula(pequeno.v, n), votos.validos));
  assert.ok(cp.length >= 1 && new Set(cp).size === cp.length);
});

test('os dez lugares mais fortes e a concentração', () => {
  const d = porCelula(pablo.v, n);
  const dez = maisFortes(d, votos.validos, 10);
  assert.equal(dez.length, 10);
  for (let i = 1; i < 10; i++) assert.ok(d[dez[i]] <= d[dez[i - 1]]);
  assert.equal(d[dez[0]], Math.max(...d));
  const c = concentracao(d);
  assert.equal(c.celulas, 44);
  assert.ok(c.fatia > 0.1 && c.fatia < 1);
  // Voto igual em todo lugar: os 10% mais fortes dão 10% da votação.
  assert.ok(Math.abs(concentracao(new Float64Array(440).fill(3)).fatia - 0.1) < 1e-9);
});

test('a busca: nome sem acento, número de urna e sigla', () => {
  assert.equal(buscar(lista, 'pablo', 8)[0].nome, 'Pablo Almeida');
  assert.equal(buscar(lista, 'iza lourenca', 8)[0].nome, 'Iza Lourença');
  assert.equal(buscar(lista, '25911', 8)[0].nome, 'Andreia da Bl');
  const pt = buscar(lista, 'PT', 8);
  assert.equal(pt[0].tipo, 'partido');
  assert.ok(pt.slice(1).every((x) => x.partido === 'PT'));
  // Sem nada digitado, os candidatos mais votados.
  const vazio = buscar(lista, '', 3);
  assert.deepEqual(vazio.map((x) => x.nome), ['Pablo Almeida', 'Professora Marli', 'Iza Lourença']);
});

test('região: a cidade toda dá a média da cidade', () => {
  const { naRegiao } = regiao;
  const densos = lista.map((x) => porCelula(x.v, n));
  const todas = [...Array(n).keys()];
  const cands = naRegiao(lista, densos, votos.validos, todas, 'candidato');
  assert.equal(lista[cands[0].i].nome, 'Pablo Almeida');
  assert.equal(cands[0].votos, 39_960);
  for (const l of cands) assert.ok(Math.abs(l.razao - 1) < 1e-9);
});

test('região: uma área, com o empate e quem foi acima da média', () => {
  const { naRegiao, acimaDaMedia, somar, vezes } = regiao;
  const densos = lista.map((x) => porCelula(x.v, n));
  const partidos = naRegiao(lista, densos, votos.validos, [81], 'partido');
  assert.deepEqual(
    partidos.slice(0, 2).map((l) => [lista[l.i].partido, l.votos]).sort(),
    [['PL', 209], ['PSD', 209]],
  );
  const validos = somar(votos.validos, [81]);
  assert.ok(Math.abs(partidos.reduce((t, l) => t + l.fatia, 0) - 1) < 1e-9);
  const acima = acimaDaMedia(naRegiao(lista, densos, votos.validos, [81], 'candidato'), validos, 5);
  for (const l of acima) assert.ok(l.razao >= 1.5 && l.votos >= Math.max(20, validos * 0.01));
  for (let k = 1; k < acima.length; k++) assert.ok(acima[k].razao <= acima[k - 1].razao);
  assert.equal(vezes(2.345), '2,3×');
});
