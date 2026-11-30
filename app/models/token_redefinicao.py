"""Token de uso único para redefinição de senha."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.datas import agora_utc, como_utc
from app.db.database import Base


class TokenRedefinicao(Base):
    """Armazena somente o hash do token enviado ao usuário."""

    __tablename__ = "tokens_redefinicao"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    expira_em = Column(DateTime(timezone=True), nullable=False)
    usado_em = Column(DateTime(timezone=True), nullable=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    usuario = relationship("Usuario")

    @staticmethod
    def calcular_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @classmethod
    def emitir(
        cls, usuario_id: int, validade_minutos: int
    ) -> tuple[TokenRedefinicao, str]:
        token = secrets.token_urlsafe(32)
        registro = cls(
            usuario_id=usuario_id,
            token_hash=cls.calcular_hash(token),
            expira_em=agora_utc() + timedelta(minutes=validade_minutos),
        )
        return registro, token

    def esta_valido(self, agora: datetime | None = None) -> bool:
        return self.usado_em is None and (agora or agora_utc()) < como_utc(self.expira_em)

    def marcar_usado(self) -> None:
        self.usado_em = agora_utc()
