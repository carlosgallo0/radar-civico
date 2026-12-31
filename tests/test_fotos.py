import io

from PIL import Image

from pipeline import fotos


def imagem(formato="JPEG", modo="RGB", tamanho=(900, 1400)):
    saida = io.BytesIO()
    Image.new(modo, tamanho, 120).save(saida, formato)
    return saida.getvalue()


class ClienteFalso:
    pedidos: list[str] = []

    def obter(self, url):
        self.pedidos.append(url)
        if "quebrada" in url:
            raise OSError("fora do ar")
        return b"<html>" if "pagina" in url else imagem()


def radar(*urls):
    return {"noticias": [{"foto": u} for u in urls], "eventos": [], "filmes": [{"foto": None}]}


def test_miniatura_pequena_e_sem_cor():
    for formato, modo in (("JPEG", "RGB"), ("PNG", "RGBA"), ("PNG", "P")):
        with Image.open(io.BytesIO(fotos.reduzir(imagem(formato, modo)))) as pronta:
            assert (pronta.format, pronta.size) == ("WEBP", fotos.EM_PE)
    with Image.open(io.BytesIO(fotos.reduzir(imagem(tamanho=(1400, 900))))) as pronta:
        assert pronta.size == fotos.DEITADA


def test_cartaz_do_tmdb_fica_inteiro_e_em_cores():
    vermelho = io.BytesIO()
    Image.new("RGB", (342, 513), (200, 20, 20)).save(vermelho, "JPEG")
    with Image.open(io.BytesIO(fotos.so_converter(vermelho.getvalue()))) as pronta:
        assert (pronta.format, pronta.size) == ("WEBP", (342, 513))
        r, g, _ = pronta.convert("RGB").getpixel((100, 100))
        assert r > g + 100


def test_troca_o_endereco_pela_miniatura(tmp_path):
    dados = radar(
        "https://a.example/1.jpg", "https://b.example/quebrada.jpg", "https://c.example/pagina"
    )
    fotos.preparar(dados, tmp_path, ClienteFalso)
    chave = fotos.nome("https://a.example/1.jpg")
    assert [n["foto"] for n in dados["noticias"]] == [chave, None, None]
    assert [a.stem for a in tmp_path.iterdir()] == [chave]


def test_nao_baixa_de_novo_e_apaga_o_que_saiu(tmp_path):
    url = "https://a.example/1.jpg"
    fotos.preparar(radar(url), tmp_path, ClienteFalso)
    (tmp_path / "velha.webp").write_bytes(b"x")
    ClienteFalso.pedidos = []
    fotos.preparar(radar(url), tmp_path, ClienteFalso)
    assert ClienteFalso.pedidos == []
    assert [a.stem for a in tmp_path.iterdir()] == [fotos.nome(url)]


def test_para_de_insistir_com_servidor_fora_do_ar(tmp_path):
    ClienteFalso.pedidos = []
    urls = [f"https://a.example/quebrada{i}.jpg" for i in range(20)]
    fotos.preparar(radar(*urls), tmp_path, ClienteFalso)
    assert len(ClienteFalso.pedidos) == fotos.FALHAS_SEGUIDAS


def test_deputados_e_senadores_dentro_de_cada_casa(tmp_path):
    dados = radar()
    dados["parlamentos"] = {
        "camara": {"membros": [{"foto": "https://camara.leg.br/1.jpg"}, {"foto": None}]},
        "senado": {"membros": [{"foto": "https://senado.leg.br/quebrada.jpg"}]},
    }
    fotos.preparar(dados, tmp_path, ClienteFalso)
    camara, sem_foto = dados["parlamentos"]["camara"]["membros"]
    assert camara["foto"] == fotos.nome("https://camara.leg.br/1.jpg")
    assert sem_foto["foto"] is None
    assert dados["parlamentos"]["senado"]["membros"][0]["foto"] is None
