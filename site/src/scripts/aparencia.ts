// O botão de claro e escuro: o site abre claro, e quem quiser troca. A escolha fica guardada só no aparelho da pessoa.
import { comTransicao, pegar } from './dom';

const raiz = document.documentElement;
const botao = pegar('#aparencia');

function usar(aparencia: string) {
  raiz.dataset.theme = aparencia;
  const rotulo = `Mudar para o modo ${aparencia === 'dark' ? 'claro' : 'escuro'}`;
  botao.title = rotulo;
  botao.setAttribute('aria-label', rotulo);
}

usar(raiz.dataset.theme!);
botao.addEventListener('click', () => {
  const nova = raiz.dataset.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem('aparencia', nova);
  comTransicao(() => usar(nova));
});
