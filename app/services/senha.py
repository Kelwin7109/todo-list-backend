"""Fluxo de solicitação e conclusão da redefinição de senha."""

from __future__ import annotations

from html import escape

from app.core.email import EnviadorDeEmail
from app.core.exceptions import TokenDeRedefinicaoInvalido
from app.core.security import HashDeSenha
from app.models import TokenRedefinicao
from app.repositories import TokenRedefinicaoRepositorio, UsuarioRepositorio


class SenhaServico:
    """Coordena tokens temporários e troca segura da senha."""

    def __init__(
        self,
        usuarios: UsuarioRepositorio,
        tokens: TokenRedefinicaoRepositorio,
        hasher: HashDeSenha,
        enviador: EnviadorDeEmail,
        url_do_front: str,
        validade_minutos: int,
    ) -> None:
        self._usuarios = usuarios
        self._tokens = tokens
        self._hasher = hasher
        self._enviador = enviador
        self._url_do_front = url_do_front.rstrip("/")
        self._validade_minutos = validade_minutos

    def solicitar_redefinicao(self, email: str) -> None:
        """Envia o link se a conta existir, sem revelar se o e-mail foi cadastrado."""
        usuario = self._usuarios.buscar_por_email(email)
        if usuario is None:
            return

        registro, token = TokenRedefinicao.emitir(usuario.id, self._validade_minutos)
        self._tokens.salvar(registro)
        link = f"{self._url_do_front}/redefinir-senha?token={token}"
        html = self._montar_html(usuario.nome, link)
        self._enviador.enviar(
            usuario.email,
            "Redefinição de senha — ToDo List",
            html,
        )

    def redefinir(self, token: str, nova_senha: str) -> None:
        """Troca a senha e marca o token como usado no mesmo commit."""
        registro = self._tokens.buscar_por_token(token)
        if registro is None or not registro.esta_valido():
            raise TokenDeRedefinicaoInvalido()

        registro.usuario.definir_senha(nova_senha, self._hasher)
        registro.marcar_usado()
        self._tokens.salvar(registro)

    def _montar_html(self, nome: str, link: str) -> str:
        nome_seguro = escape(nome)
        return (
            f"<p>Olá, {nome_seguro}!</p>"
            "<p>Recebemos um pedido para redefinir a senha da sua conta no ToDo List.</p>"
            f'<p><a href="{link}">Criar uma nova senha</a></p>'
            f"<p>O link vale por {self._validade_minutos} minutos e funciona uma vez só. "
            "Se não foi você que pediu, ignore este e-mail: sua senha continua a mesma.</p>"
        )
