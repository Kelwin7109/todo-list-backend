"""Envio de e-mails por Resend ou pelo terminal durante o desenvolvimento."""

from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from app.core.exceptions import FalhaNoEnvioDeEmail


class EnviadorDeEmail(ABC):
    """Contrato comum para implementações de envio de e-mail."""

    @abstractmethod
    def enviar(self, para: str, assunto: str, html: str) -> None:
        """Envia uma mensagem ou levanta FalhaNoEnvioDeEmail."""


class EnviadorResend(EnviadorDeEmail):
    """Envia mensagens pela API HTTP do Resend."""

    URL = "https://api.resend.com/emails"

    def __init__(
        self,
        chave: str,
        remetente: str,
        transporte: httpx.BaseTransport | None = None,
    ) -> None:
        self._chave = chave
        self._remetente = remetente
        self._transporte = transporte

    def enviar(self, para: str, assunto: str, html: str) -> None:
        corpo = {"from": self._remetente, "to": [para], "subject": assunto, "html": html}
        try:
            with httpx.Client(timeout=10, transport=self._transporte) as cliente:
                resposta = cliente.post(
                    self.URL,
                    headers={"Authorization": f"Bearer {self._chave}"},
                    json=corpo,
                )
        except httpx.HTTPError as erro:
            raise FalhaNoEnvioDeEmail() from erro

        if resposta.is_error:
            # O detalhe ajuda a corrigir configuração sem expor o erro ao usuário.
            print(f"[Resend] {resposta.status_code}: {resposta.text}")
            raise FalhaNoEnvioDeEmail()


class EnviadorNoConsole(EnviadorDeEmail):
    """Mostra o link no terminal quando não há chave do Resend configurada."""

    def enviar(self, para: str, assunto: str, html: str) -> None:
        print(
            f"\n[E-mail NÃO enviado: RESEND_API_KEY vazia]\n"
            f"Para: {para}\nAssunto: {assunto}\n{html}\n"
        )
