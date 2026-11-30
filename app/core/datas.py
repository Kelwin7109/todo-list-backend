"""Funções para trabalhar com datas."""

from datetime import datetime, timezone


def agora_utc() -> datetime:
    """Retorna o instante atual com fuso UTC para evitar datas ambíguas entre servidores."""
    return datetime.now(timezone.utc)


def como_utc(valor: datetime) -> datetime:
    """Trata datas sem fuso vindas do SQLite como UTC."""
    return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)
