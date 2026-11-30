"""Provedores de dependência: montam os objetos que as rotas usam.

Concentrar a montagem aqui tem um efeito prático: a rota declara que precisa
de um TarefaServico e não sabe quantas peças existem por trás dele. Se
amanhã o serviço passar a receber um colaborador novo, muda este módulo — e
nenhuma rota.
"""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import obter_configuracao
from app.core.email import EnviadorDeEmail, EnviadorNoConsole, EnviadorResend
from app.core.exceptions import NaoAutenticado
from app.core.security import HashBcrypt, HashDeSenha, TokenJWT
from app.db.database import obter_sessao
from app.models.usuario import Usuario
from app.repositories import (
    TarefaRepositorio,
    TokenRedefinicaoRepositorio,
    UsuarioRepositorio,
)
from app.services import AnalyticsServico, SenhaServico, TarefaServico, UsuarioServico

# Deixa a ausencia de token seguir pelo tratador de erros de dominio da API.
_esquema_bearer = HTTPBearer(
    auto_error=False, description="Token recebido no login"
)


def obter_hasher() -> HashDeSenha:
    """Implementação de hash usada pela aplicação."""
    return HashBcrypt()


def obter_tokens() -> TokenJWT:
    """Emissor/leitor de tokens, com o segredo e a validade da configuração."""
    config = obter_configuracao()
    return TokenJWT(config.segredo_jwt(), config.jwt_expira_minutos)


def obter_usuario_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    tokens: TokenJWT = Depends(obter_tokens),
) -> UsuarioServico:
    """Serviço de usuários, com repositório, hasher e tokens já injetados."""
    return UsuarioServico(UsuarioRepositorio(sessao), hasher, tokens)


def obter_tarefa_servico(
    sessao: Session = Depends(obter_sessao),
) -> TarefaServico:
    """Serviço de tarefas, com o repositório de que depende."""
    return TarefaServico(TarefaRepositorio(sessao))


def obter_analytics_servico(
    sessao: Session = Depends(obter_sessao),
) -> AnalyticsServico:
    """Serviço de analytics, usando o repositório de tarefas da sessão."""
    return AnalyticsServico(TarefaRepositorio(sessao))


def obter_enviador_de_email() -> EnviadorDeEmail:
    """Usa o Resend se houver chave; sem ela, imprime o e-mail no terminal."""
    config = obter_configuracao()
    if config.resend_api_key:
        return EnviadorResend(config.resend_api_key, config.email_remetente)
    return EnviadorNoConsole()


def obter_senha_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    enviador: EnviadorDeEmail = Depends(obter_enviador_de_email),
) -> SenhaServico:
    """Monta o fluxo de redefinição com uma sessão compartilhada."""
    config = obter_configuracao()
    return SenhaServico(
        UsuarioRepositorio(sessao),
        TokenRedefinicaoRepositorio(sessao),
        hasher,
        enviador,
        config.frontend_url,
        config.redefinicao_expira_minutos,
    )


def obter_usuario_atual(
    credenciais: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_esquema_bearer)
    ],
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> Usuario:
    """Identifica o usuario da requisicao a partir do token."""
    if credenciais is None:
        raise NaoAutenticado()
    return servico.usuario_do_token(credenciais.credentials)


# Use UsuarioAtual como tipo do parametro nas rotas que exigem login.
UsuarioAtual = Annotated[Usuario, Depends(obter_usuario_atual)]
