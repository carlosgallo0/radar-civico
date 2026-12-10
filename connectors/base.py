"""Interface comum dos conectores."""

import hashlib
from datetime import datetime
from typing import Any, Literal, Protocol
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import BaseModel

TipoItem = Literal["noticia", "ato_oficial", "proposicao", "lei", "evento", "indicador", "post"]

_PARAMETROS_DE_RASTREIO = {"fbclid", "gclid", "igshid"}


def url_canonica(url: str) -> str:
    """Remove fragmento e parâmetros de rastreio, para a mesma página ter sempre a mesma URL."""
    partes = urlsplit(url.strip())
    consulta = [
        (chave, valor)
        for chave, valor in parse_qsl(partes.query, keep_blank_values=True)
        if not chave.lower().startswith("utm_") and chave.lower() not in _PARAMETROS_DE_RASTREIO
    ]
    return urlunsplit(
        (partes.scheme.lower(), partes.netloc.lower(), partes.path, urlencode(consulta), "")
    )


def sha256(*partes: str) -> str:
    return hashlib.sha256("\n".join(partes).encode()).hexdigest()


class RawItem(BaseModel):
    """O que a fonte disse, quase sem tratamento."""

    source_id: str
    url: str
    payload: dict[str, Any]

    @property
    def hash(self) -> str:
        """Muda quando o conteúdo muda, para guardar também as correções da fonte."""
        conteudo = "\n".join(f"{k}={self.payload[k]}" for k in sorted(self.payload))
        return sha256(self.source_id, self.url, conteudo)


class Item(BaseModel):
    source_id: str
    tipo: TipoItem
    titulo: str
    url: str
    linha_fina: str | None = None
    publicado_em: datetime | None = None

    @property
    def hash(self) -> str:
        """Um item por URL."""
        return sha256(self.url)


class Conector(Protocol):
    name: str

    def fetch(self, since: datetime) -> list[RawItem]: ...

    def parse(self, raw: RawItem) -> list[Item]: ...
