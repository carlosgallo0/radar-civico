// node --test: a Câmara de BH no formato das outras casas (lib/cmbh.ts; ADR 0022).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { epicosDaComissao, montarCmbh } from '../src/lib/cmbh.ts';

const vereador = (id, nome, partido, extra = {}) => ({
  id,
  nome,
  url: `https://www.cmbh.mg.gov.br/vereadores/${id}`,
  partido,
  bloco: null,
  liderancas: [],
  foto: null,
  credito: 'Câmara Municipal de Belo Horizonte',
  comissoes: [],
  conta: { projetos: 3, requerimentos: 2, leis: 0, relatorias: 1 },
  recentes: [],
  condicao: 'titular',
  partido_eleicao: partido,
  mudou_de_partido: false,
  votos_2024: 1000,
  genero: 'feminino',
  desde: '2025-01-01',
  desde_origem: 'posse',
  ...extra,
});

const comissao = (id, nome, tipo, membros) => ({
  id,
  nome,
  tipo,
  permanente: tipo === 'Permanente',
  url: `https://www.cmbh.mg.gov.br/${id}`,
  assuntos: [],
  reuniao_fixa: null,
  prazo: null,
  membros,
  proximas: [],
  ultimas: [],
  no_mes: { reunioes: 0, visitas: 0, audiencias: 0 },
  pauta: null,
});

const radar = {
  atualizado_em: '2026-12-30T12:00:00+00:00',
  vereadores: [
    vereador('iza-lourenca', 'Iza Lourença', 'PSOL'),
    vereador('arruda', 'Arruda', 'Republicanos', { genero: 'masculino', bloco: 'BH Merece Mais' }),
  ],
  camara: {
    comissoes: [
      comissao('saude-e-saneamento', 'Saúde e Saneamento', 'Permanente', [
        { id: 'iza-lourenca', nome: 'Iza Lourença', cargo: 'Presidente', suplente: false },
        { id: 'arruda', nome: 'Arruda', cargo: null, suplente: true },
        { id: 'quem-saiu', nome: 'Quem Saiu', cargo: null, suplente: false },
      ]),
      comissao('cpi-x', 'CPI: Educação', 'CPI', []),
    ],
    outras_comissoes: [],
    pautas_desde: '2026-02-03',
    resumo: { proxima: null },
  },
  composicao: { cmbh: { cadeiras: 41, maioria: 21, dois_tercos: 28, em_exercicio: {}, saidas: [] } },
};

test('sem vereadores, nada de casa', () => {
  assert.equal(montarCmbh({ atualizado_em: radar.atualizado_em }), null);
});

test('os vereadores viram parlamentares com o id da casa e o que só BH tem', () => {
  const casa = montarCmbh(radar);
  assert.equal(casa.id, 'cmbh');
  assert.equal(casa.lugar, 'bh');
  assert.deepEqual([casa.cadeiras, casa.maioria, casa.dois_tercos], [41, 21, 28]);
  assert.equal(casa.tres_quintos, undefined);
  const [iza] = casa.membros;
  assert.equal(iza.id, 'cmbh-iza-lourenca');
  assert.equal(iza.votos_2024, 1000);
  assert.equal(iza.conta.requerimentos, 2);
  assert.equal(iza.uf, null);
  assert.equal(casa.lido_em, '2026-12-30');
});

test('as comissões levam o partido de quem está em exercício, o tipo das outras casas e o nome sem o tipo', () => {
  const casa = montarCmbh(radar);
  const [saude, cpi] = casa.comissoes;
  assert.equal(saude.tipo, 'permanente');
  assert.deepEqual(
    saude.membros.map((m) => [m.id, m.partido, m.presidente]),
    [
      ['iza-lourenca', 'PSOL', true],
      ['arruda', 'Republicanos', false],
      ['quem-saiu', null, false],
    ],
  );
  assert.equal(cpi.tipo, 'cpi');
  assert.equal(cpi.curto, 'Educação');
  assert.equal(cpi.mini, 'Educação');
  assert.deepEqual(cpi.epicos, ['orcamento_gestao', 'redes_humanas']);
});

test('os épicos das comissões: a tabela primeiro, o nome depois', () => {
  assert.deepEqual(epicosDaComissao({ id: 'saude-e-saneamento', nome: 'x', tipo: 'Permanente' }), [
    'redes_humanas',
    'saneamento_clima',
  ]);
  assert.deepEqual(epicosDaComissao({ id: 'z', nome: 'Estudo: Gastronomia, Moda e Turismo', tipo: 'Estudo' }), ['ia_trabalho']);
});
