import asyncio
import os
import secrets
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette.requests import Request

os.environ["JWT_SECRET"] = secrets.token_urlsafe(32)
os.environ["MYSQL_USER"] = "isolated-test-user"
os.environ["MYSQL_PASSWORD"] = "isolated-test-password"

import jwt

from main import (
    JWT_ALGORITHM,
    JWT_SECRET,
    criar_token,
    security,
    validar_segredo_jwt,
    verificar_admin,
    verificar_token,
)


class ValidacaoSegredoJWTTests(unittest.TestCase):
    def test_aceita_chaves_criptograficamente_aleatorias(self):
        for chave in (secrets.token_urlsafe(32), secrets.token_hex(32)):
            with self.subTest(formato="chave aleatória"):
                self.assertEqual(validar_segredo_jwt(chave), chave)

    def test_rejeita_segredos_vazios_de_exemplo_curto_ou_previsiveis(self):
        chaves_invalidas = (
            None,
            "",
            "replace-with-" + secrets.token_urlsafe(32),
            "curta",
            "a" * 64,
            "abcdefghijklmnop" + "p" * 40,
            "a1B2c3D4e5F6g7H8" * 2,
            "abcdefghijklmnopqrstuvwxyzABCDEF",
            "qwertyuiopasdfghjklzxcvbnm123456",
        )

        for chave in chaves_invalidas:
            with self.subTest(chave="omitida" if chave is None else "inválida"):
                with self.assertRaises(RuntimeError):
                    validar_segredo_jwt(chave)

    def test_gera_e_valida_tokens_sem_alterar_as_regras_de_autenticacao(self):
        token = criar_token(42, "cidadao")
        credenciais = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials=token,
        )
        self.assertEqual(verificar_token(credenciais), 42)

        for token_invalido in (
            "token-invalido",
            jwt.encode(
                {
                    "sub": "42",
                    "tipo": "cidadao",
                    "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
                },
                JWT_SECRET,
                algorithm=JWT_ALGORITHM,
            ),
        ):
            credenciais_invalidas = HTTPAuthorizationCredentials(
                scheme="Bearer",
                credentials=token_invalido,
            )
            with self.subTest(token="inválido ou expirado"):
                with self.assertRaises(HTTPException) as contexto:
                    verificar_token(credenciais_invalidas)
                self.assertEqual(contexto.exception.status_code, 401)

    def test_rejeita_requisicao_sem_autenticacao(self):
        request = Request({"type": "http", "headers": []})
        with self.assertRaises(HTTPException) as contexto:
            asyncio.run(security(request))
        self.assertEqual(contexto.exception.status_code, 401)

    def test_bloqueia_usuario_comum_na_verificacao_administrativa(self):
        with patch("main.conectar_banco") as conectar_banco:
            cursor = conectar_banco.return_value.cursor.return_value
            cursor.fetchone.return_value = {"tipo": "cidadao"}

            with self.assertRaises(HTTPException) as contexto:
                verificar_admin(usuario_id=42)

        self.assertEqual(contexto.exception.status_code, 403)

    def test_permite_administrador_autorizado(self):
        with patch("main.conectar_banco") as conectar_banco:
            cursor = conectar_banco.return_value.cursor.return_value
            cursor.fetchone.return_value = {"tipo": "admin"}

            self.assertEqual(verificar_admin(usuario_id=5), 5)


if __name__ == "__main__":
    unittest.main()
