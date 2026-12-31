// As contas e as frases do "Meu território", sem dado nenhum dentro: valem na montagem da página
// e no navegador (scripts/territorio), e são testadas em site/tests/territorio.test.mjs.

export interface Numero {
  id: string;
  epico: string;
  /** Casas depois da vírgula. */
  casas: number;
  antesDo: string;
  depoisDo: string;
  /** Qual ponta é a boa; sem isso, o número só descreve e não julga. */
  melhor?: 'alto' | 'baixo';
  bh: number;
  valores: Record<string, number>;
  /** O mesmo número num ano mais antigo ("Em 2010", "De 2010 a 2014"), quando a conta não mudou no caminho. */
  antes?: { quando: string; bh: number; valores: Record<string, number> };
}
export interface Obras {
  bh: { em_obra: number; paradas: number };
  territorios: Record<string, { em_obra: string[]; paradas: string[] }>;
}

export const escrever = (n: Numero, v: number) =>
  `${n.antesDo}${v.toLocaleString('pt-BR', { minimumFractionDigits: n.casas, maximumFractionDigits: n.casas })}${n.depoisDo}`;

/** Diferença menor que esta parte do número da cidade é empate: a conta não é tão precisa. */
const EMPATE = 0.05;
export type Situacao = 'melhor' | 'pior' | 'acima' | 'abaixo' | 'igual';
export function situacao(n: Numero, v: number): Situacao {
  if (Math.abs(v - n.bh) <= EMPATE * Math.abs(n.bh)) return 'igual';
  const acima = v > n.bh;
  if (!n.melhor) return acima ? 'acima' : 'abaixo';
  return acima === (n.melhor === 'alto') ? 'melhor' : 'pior';
}
const DIZ: Record<Situacao, string> = {
  melhor: 'Melhor que a cidade',
  pior: 'Pior que a cidade',
  acima: 'Acima da cidade',
  abaixo: 'Abaixo da cidade',
  igual: 'Parecido com a cidade',
};

/** "o mais alto", "o 2º mais baixo": o lugar na fila, contado da ponta mais perto. */
export function lugar(n: Numero, v: number) {
  const todos = Object.values(n.valores);
  const acima = todos.filter((x) => x > v).length;
  const abaixo = todos.filter((x) => x < v).length;
  // Com empate na ponta (vários zeros), o número é "um dos mais", e não "o mais".
  const iguais = todos.length - acima - abaixo;
  const [antes, ponta] = acima <= abaixo ? [acima, 'alto'] : [abaixo, 'baixo'];
  if (antes === 0) return iguais > 1 ? `um dos ${iguais} mais ${ponta}s` : `o mais ${ponta}`;
  return `o ${antes + 1}º mais ${ponta}`;
}

/** A frase de comparação: o veredito, que vai em destaque, e o resto. */
export function comparar(n: Numero, t: string): [string, string] {
  const v = n.valores[t];
  if (v === undefined) return ['', `Sem dado para este território. Em BH, ${escrever(n, n.bh)}.`];
  const antes = n.antes?.valores[t];
  return [
    DIZ[situacao(n, v)],
    `, que tem ${escrever(n, n.bh)}. É ${lugar(n, v)} entre ${Object.keys(n.valores).length} territórios.` +
      (antes === undefined ? '' : ` ${n.antes!.quando}, era ${escrever(n, antes)}.`),
  ];
}

/** Quantos números são melhores e piores que os da cidade. */
export function placar(numeros: Numero[], t: string) {
  const conta = { melhor: 0, pior: 0, igual: 0 };
  for (const n of numeros) {
    const v = n.valores[t];
    if (v === undefined || !n.melhor) continue;
    conta[situacao(n, v) as keyof typeof conta]++;
  }
  return conta;
}

const FAIXAS = 5;
/** Os degraus de cor do mapa: cinco grupos com mais ou menos o mesmo número de territórios. */
export function degraus(n: Numero) {
  const ordem = Object.values(n.valores).sort((a, b) => a - b);
  const cortes = [
    ...new Set(Array.from({ length: FAIXAS - 1 }, (_, i) => ordem[Math.floor(((i + 1) * ordem.length) / FAIXAS)])),
  ].filter((c) => c > ordem[0]);
  const grupos = [ordem[0], ...cortes].map((de, i) => {
    const nele = ordem.filter((v) => v >= de && (i === cortes.length || v < cortes[i]));
    return { de: nele[0], ate: nele.at(-1)! };
  });
  return {
    grupos,
    /** De 0 (o grupo mais baixo) a grupos.length - 1. */
    de: (v: number) => cortes.filter((c) => v >= c).length,
  };
}

const lista = (temas: string[]) => {
  const conta = new Map<string, number>();
  for (const t of temas) conta.set(t, (conta.get(t) ?? 0) + 1);
  const nomes = [...conta].sort((a, b) => b[1] - a[1]).map(([t, n]) => (n > 1 ? `${t} (${n})` : t));
  return new Intl.ListFormat('pt-BR').format(nomes).toLowerCase();
};
export function contarObras(o: Obras, t: string) {
  const { em_obra, paradas } = o.territorios[t] ?? { em_obra: [], paradas: [] };
  const partes = [
    em_obra.length > 0 && `Em andamento: ${lista(em_obra)}.`,
    paradas.length > 0 && `Paradas: ${lista(paradas)}.`,
    `Na cidade, são ${o.bh.em_obra} em andamento e ${o.bh.paradas} paradas.`,
  ];
  return {
    ...(em_obra.length + paradas.length
      ? {
          valor: `${em_obra.length} e ${paradas.length}`,
          diz: 'obras da Prefeitura em andamento e paradas, nessa ordem',
        }
      : { valor: 'Nenhuma', diz: 'obra da Prefeitura em andamento nem parada' }),
    detalhe: partes.filter(Boolean).join(' '),
  };
}

/** Para achar o bairro sem ligar para acento, maiúscula ou espaço a mais. */
export const simples = (s: string) =>
  s
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
/** O bairro digitado: igual ou, se só um começar assim, esse. */
export function acharBairro(bairros: string[], digitado: string): string | undefined {
  const alvo = simples(digitado);
  if (!alvo) return undefined;
  const igual = bairros.find((b) => simples(b) === alvo);
  if (igual) return igual;
  const comecam = bairros.filter((b) => simples(b).startsWith(alvo));
  return comecam.length === 1 ? comecam[0] : undefined;
}
