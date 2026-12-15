// Quem faz o Radar e como falar com ele.
export const autor = {
  nome: 'Carlos Gallo',
  email: 'carlos.gallo.tech@gmail.com',
  /** Vazia, o rodapé avisa que a chave chega em breve. */
  chavePix: '',
};

// O FormSubmit recebe o formulário e manda o e-mail, sem servidor nosso nem conta.
// Na primeira sugestão ele pede, por e-mail, que o endereço confirme; depois dá para trocar
// o endereço aqui pelo código que ele manda, e o e-mail some do código da página.
export const enderecoDasSugestoes = `https://formsubmit.co/ajax/${autor.email}`;
