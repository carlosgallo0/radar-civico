"""Apaga do banco tudo das fontes que não deixam arquivar (`prazo_horas` no catálogo).

Roda antes do backup, que fica guardado por 90 dias. A próxima coleta lê de novo o que ainda
está no prazo: uv run python -m pipeline.efemeras
"""

from pipeline import banco, fontes

if __name__ == "__main__":
    with banco.conectar() as conn:
        for fonte in fontes.carregar():
            if fonte.prazo_horas:
                print(fonte.id, banco.apagar_vencidas(conn, fonte.id, 0), "apagadas")
