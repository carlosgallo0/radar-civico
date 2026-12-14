// O avião de papel do topo, o cafezinho e os "+" do rodapé.
import { pegar, todos } from './dom';

/* Sugestões ----------------------------------------------------------------- */
const janela = pegar<HTMLDialogElement>('#sugestao');
const form = pegar<HTMLFormElement>('#form-sugestao');
const aviso = pegar('#sugestao-aviso');
const enviar = pegar<HTMLButtonElement>('.enviar', form);
const texto = pegar<HTMLTextAreaElement>('textarea', form);

function avisar(mensagem: string, tipo: 'erro' | 'ok' | '' = '') {
  aviso.textContent = mensagem;
  aviso.dataset.tipo = tipo;
}

pegar('#sugerir').addEventListener('click', () => {
  if (form.dataset.enviado) {
    form.reset();
    delete form.dataset.enviado;
    avisar('');
  }
  janela.showModal();
  texto.focus();
});
for (const b of todos('[data-fechar]', janela)) b.addEventListener('click', () => janela.close());
// Clique fora da caixa fecha, como o Esc.
janela.addEventListener('click', (e) => {
  if (e.target === janela) janela.close();
});

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const dados = new FormData(form);
  const valor = (nome: string) => String(dados.get(nome) ?? '').trim();
  const email = valor('email');
  // Nada é obrigatório, mas alguma caixa de texto precisa dizer alguma coisa.
  const textos = Object.fromEntries(todos<HTMLTextAreaElement>('textarea', form).map((t) => [t.name, valor(t.name)]));
  if (!Object.values(textos).some(Boolean)) {
    avisar('Escreva alguma coisa antes de enviar.', 'erro');
    texto.focus();
    return;
  }
  if (email && !pegar<HTMLInputElement>('[name=email]', form).checkValidity()) {
    avisar('Esse e-mail parece incompleto.', 'erro');
    return;
  }
  // Robô caiu no pote de mel: finge que foi.
  if (dados.get('_honey')) return concluir();

  enviar.disabled = true;
  avisar('Enviando…');
  try {
    const resposta = await fetch(form.dataset.endereco!, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({
        _subject: 'Sugestão para o Radar Cívico',
        _template: 'table',
        ...(email && { _replyto: email }),
        Eixo: dados.getAll('eixo').join(', ') || '(nenhum)',
        Instância: dados.getAll('instancia').join(', ') || '(nenhuma)',
        ...Object.fromEntries(Object.entries(textos).map(([nome, t]) => [nome, t || '—'])),
        Nome: valor('nome') || '(não disse)',
        'E-mail': email || '(não deixou)',
      }),
    });
    const corpo = await resposta.json().catch(() => ({}));
    if (!resposta.ok || String(corpo.success) !== 'true') throw new Error(corpo.message ?? resposta.status);
    concluir();
  } catch {
    const para = form.dataset.email!;
    aviso.dataset.tipo = 'erro';
    aviso.replaceChildren(
      'Não deu para enviar agora. Tente de novo ou escreva para ',
      Object.assign(document.createElement('a'), { href: `mailto:${para}`, textContent: para }),
      '.',
    );
  } finally {
    enviar.disabled = false;
  }
});

function concluir() {
  form.reset();
  form.dataset.enviado = 'sim';
  avisar('Recebido. Obrigado pela sugestão!', 'ok');
}

/* Cafezinho ----------------------------------------------------------------- */
for (const b of todos('[data-copiar]')) {
  b.addEventListener('click', async () => {
    await navigator.clipboard.writeText(b.dataset.copiar!);
    b.textContent = 'Chave copiada';
  });
}

/* Os "+" do rodapé: um painel aberto por vez; o mesmo botão fecha. ------------ */
const botoes = todos('.rodape .mais button');
for (const b of botoes) {
  b.addEventListener('click', () => {
    const abrir = b.getAttribute('aria-expanded') !== 'true';
    for (const outro of botoes) {
      const meu = outro === b && abrir;
      outro.setAttribute('aria-expanded', String(meu));
      pegar(`#${outro.getAttribute('aria-controls')}`).hidden = !meu;
    }
  });
}
