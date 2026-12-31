// Uma caixa de busca com lista de sugestões (o padrão "combobox" da ARIA), para o mapa de votos:
// o candidato no modo Candidato e o bairro no modo Região.
//
// - Ao focar, mostra as sugestões sem nada digitado; a cada letra, de novo.
// - Setas andam pela lista, Enter escolhe (a primeira, se nenhuma estiver marcada), Esc fecha.
// - Clicar numa sugestão escolhe sem tirar o foco da caixa antes da hora.

export interface Opcao {
  nome: string;
  /** O que vem em cinza depois do nome. */
  detalhe?: string;
  /** O número alinhado à direita. */
  numero?: string;
  cor?: string;
  escolher: () => void;
}

export function combobox(
  entrada: HTMLInputElement,
  lista: HTMLUListElement,
  achar: (termo: string) => Opcao[] | Promise<Opcao[]>,
  nada = 'Nada encontrado.',
) {
  let achadas: Opcao[] = [];
  let marcada = -1;

  const fechar = () => {
    lista.hidden = true;
    entrada.setAttribute('aria-expanded', 'false');
    entrada.removeAttribute('aria-activedescendant');
    marcada = -1;
  };
  const marcar = (k: number) => {
    marcada = k;
    for (const [j, li] of [...lista.children].entries()) li.setAttribute('aria-selected', String(j === k));
    if (k >= 0) {
      entrada.setAttribute('aria-activedescendant', lista.children[k].id);
      lista.children[k].scrollIntoView({ block: 'nearest' });
    } else entrada.removeAttribute('aria-activedescendant');
  };
  const escolher = (o: Opcao) => {
    o.escolher();
    fechar();
  };
  const listar = async () => {
    achadas = await achar(entrada.value);
    lista.replaceChildren(
      ...achadas.map((o, k) => {
        const li = document.createElement('li');
        li.id = `${lista.id}-${k}`;
        li.setAttribute('role', 'option');
        li.setAttribute('aria-selected', 'false');
        const q = document.createElement('i');
        if (o.cor) q.style.background = o.cor;
        const nome = document.createElement('span');
        nome.textContent = o.nome;
        if (o.detalhe) {
          const s = document.createElement('small');
          s.textContent = ` ${o.detalhe}`;
          nome.append(s);
        }
        const b = document.createElement('b');
        b.textContent = o.numero ?? '';
        li.append(q, nome, b);
        li.addEventListener('pointerdown', (e) => e.preventDefault());
        li.addEventListener('click', () => escolher(o));
        return li;
      }),
    );
    if (!achadas.length) {
      const li = document.createElement('li');
      li.className = 'mapa-votos-rotulo';
      li.textContent = nada;
      lista.append(li);
    }
    lista.hidden = false;
    entrada.setAttribute('aria-expanded', 'true');
    marcar(-1);
  };

  entrada.addEventListener('input', listar);
  entrada.addEventListener('focus', () => {
    entrada.select();
    listar();
  });
  entrada.addEventListener('blur', fechar);
  entrada.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (lista.hidden) return void listar();
      const n = achadas.length;
      if (n) marcar(e.key === 'ArrowDown' ? (marcada + 1) % n : (marcada - 1 + n) % n);
    } else if (e.key === 'Enter') {
      e.preventDefault();
      const o = achadas[Math.max(marcada, 0)];
      if (o) escolher(o);
    } else if (e.key === 'Escape' && !lista.hidden) {
      e.stopPropagation();
      fechar();
    }
  });
}
