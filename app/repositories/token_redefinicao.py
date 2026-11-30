"""Consultas de persistência dos tokens de redefinição."""

from app.models import TokenRedefinicao
from app.repositories.base import RepositorioBase


class TokenRedefinicaoRepositorio(RepositorioBase[TokenRedefinicao]):
    @property
    def modelo(self) -> type[TokenRedefinicao]:
        return TokenRedefinicao

    def buscar_por_token(self, token: str) -> TokenRedefinicao | None:
        token_hash = TokenRedefinicao.calcular_hash(token)
        return (
            self.sessao.query(TokenRedefinicao)
            .filter(TokenRedefinicao.token_hash == token_hash)
            .first()
        )
