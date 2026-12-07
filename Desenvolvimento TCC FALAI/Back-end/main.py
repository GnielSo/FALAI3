import logging
import math
import os
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Literal

import jwt
import mysql.connector
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, File, Form, UploadFile, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from mysql.connector import Error as MySQLError, IntegrityError
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field, ValidationError, field_validator
from PIL import Image, UnidentifiedImageError

app = FastAPI()
logger = logging.getLogger(__name__)

load_dotenv()

APP_ENV = os.getenv("APP_ENV", "development").lower()
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DATABASE", "falai"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "charset": "utf8mb4",
    "collation": "utf8mb4_unicode_ci",
    "autocommit": False,
    "sql_mode": (
        "STRICT_ALL_TABLES,"
        "NO_ZERO_DATE,"
        "NO_ZERO_IN_DATE,"
        "ERROR_FOR_DIVISION_BY_ZERO,"
        "NO_ENGINE_SUBSTITUTION"
    ),
}
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500"
    ).split(",")
    if origin.strip()
]

def validar_segredo_jwt(secret):
    if not secret:
        raise RuntimeError("Configure JWT_SECRET no arquivo .env ou no ambiente.")

    mensagem_erro = (
        "JWT_SECRET inseguro ou inválido. Configure uma chave aleatória com "
        "pelo menos 32 bytes, gerada por uma fonte criptograficamente segura "
        "(por exemplo, secrets.token_urlsafe(32))."
    )
    if not isinstance(secret, str):
        raise RuntimeError(mensagem_erro)

    if secret != secret.strip():
        raise RuntimeError(mensagem_erro)

    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError(mensagem_erro)

    normalizado = "".join(
        caractere for caractere in secret.casefold() if caractere.isalnum()
    )
    marcadores_fracos = (
        "replacewith",
        "changeme",
        "yoursecret",
        "yourkey",
        "example",
        "placeholder",
        "sample",
        "password",
        "default",
        "secretkey",
    )
    if any(marcador in normalizado for marcador in marcadores_fracos):
        raise RuntimeError(mensagem_erro)

    sequencias = (
        "abcdefghijklmnopqrstuvwxyz",
        "0123456789",
        "qwertyuiop",
        "asdfghjkl",
        "zxcvbnm",
    )
    for sequencia in sequencias:
        for inicio in range(len(sequencia) - 7):
            trecho = sequencia[inicio:inicio + 8]
            if trecho in normalizado or trecho[::-1] in normalizado:
                raise RuntimeError(mensagem_erro)

    frequencias = Counter(secret)
    if len(frequencias) < 8:
        raise RuntimeError(mensagem_erro)

    entropia = -sum(
        (frequencia / len(secret)) * math.log2(frequencia / len(secret))
        for frequencia in frequencias.values()
    )
    if entropia < 3.5:
        raise RuntimeError(mensagem_erro)

    for tamanho_padrao in range(1, min(16, len(secret) // 2) + 1):
        if (
            len(secret) % tamanho_padrao == 0
            and secret == secret[:tamanho_padrao] * (len(secret) // tamanho_padrao)
        ):
            raise RuntimeError(mensagem_erro)

    return secret


JWT_SECRET = validar_segredo_jwt(JWT_SECRET)

if not MYSQL_CONFIG["user"] or not MYSQL_CONFIG["password"]:
    raise RuntimeError(
        "Configure MYSQL_USER e MYSQL_PASSWORD no arquivo .env ou no ambiente."
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


CAMPOS_DENUNCIA_PT = {
    "titulo": "Título",
    "descricao": "Descrição",
    "categoria": "Categoria",
    "gravidade": "Gravidade",
    "bairro": "Bairro",
    "endereco": "Endereço",
    "latitude": "Latitude",
    "longitude": "Longitude",
    "foto": "Fotografia",
}


def formatar_erros_validacao(erro):
    erros = []
    for item in erro.errors():
        loc = item.get("loc", ())
        campo = str(loc[-1]) if loc else "dados"
        tipo = item.get("type", "")
        mensagem = item.get("msg", "")

        if campo in CAMPOS_DENUNCIA_PT:
            rotulo = CAMPOS_DENUNCIA_PT[campo]
            if tipo in ("string_too_short", "string_too_long"):
                contexto = item.get("ctx", {})
                minimo = contexto.get("min_length")
                maximo = contexto.get("max_length")
                if minimo is not None:
                    mensagem = f"{rotulo}: informe pelo menos {minimo} caracteres."
                elif maximo is not None:
                    mensagem = f"{rotulo}: limite máximo de {maximo} caracteres."
            elif tipo == "literal_error":
                mensagem = f"{rotulo}: use Baixa, Média ou Crítica."
            elif tipo in ("float_parsing", "int_parsing"):
                mensagem = f"{rotulo}: informe um número válido."
            elif tipo == "greater_than_equal" or tipo == "greater_than":
                mensagem = f"{rotulo}: valor abaixo do limite permitido."
            elif tipo == "less_than_equal" or tipo == "less_than":
                mensagem = f"{rotulo}: valor acima do limite permitido."
            elif tipo == "missing":
                mensagem = f"{rotulo}: campo obrigatório."
            else:
                mensagem = f"{rotulo}: valor inválido."
        else:
            mensagem = "Campo inválido ou ausente."

        erros.append({"field": campo, "message": mensagem})

    return {
        "detail": "Dados da denúncia inválidos.",
        "errors": erros,
    }


@app.exception_handler(RequestValidationError)
async def tratar_validacao_requisicao(
    request: Request,
    exc: RequestValidationError
):
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=422,
        content=formatar_erros_validacao(exc),
    )


class UsuarioCadastro(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)


senha_hash = PasswordHash.recommended()
security = HTTPBearer()


class UsuarioLogin(BaseModel):
    email: EmailStr
    senha: str


class DenunciaCadastro(BaseModel):
    titulo: str = Field(min_length=3, max_length=150)
    descricao: str = Field(min_length=10, max_length=700)
    categoria: str = Field(min_length=2, max_length=80)
    gravidade: Literal["Baixa", "Média", "Crítica"] = "Média"
    bairro: str = Field(min_length=2, max_length=120)
    endereco: str | None = Field(default=None, max_length=255)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator(
        "titulo",
        "descricao",
        "categoria",
        "bairro",
        "endereco",
        mode="before",
    )
    @classmethod
    def remover_espacos_extras(cls, valor):
        if valor is None:
            return None
        if not isinstance(valor, str):
            return valor
        return valor.strip()


class AtualizarStatus(BaseModel):
    status: Literal["Registrado", "Validado", "Em Atendimento", "Resolvido"]


def criar_token(usuario_id, tipo):
    expiracao = datetime.now(timezone.utc) + timedelta(
        minutes=JWT_EXPIRE_MINUTES
    )

    dados = {
        "sub": str(usuario_id),
        "tipo": tipo,
        "exp": expiracao
    }

    token = jwt.encode(
        dados,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )

    return token


def verificar_token(
    credenciais: HTTPAuthorizationCredentials = Depends(security)
):
    token = credenciais.credentials

    try:
        dados = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )

        usuario_id = int(dados["sub"])

        return usuario_id

    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(
            status_code=401,
            detail="Token inválido ou expirado."
        )


def verificar_admin(
    usuario_id: int = Depends(verificar_token)
):
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT tipo FROM usuarios WHERE id = %s",
            (usuario_id,)
        )

        usuario = cursor.fetchone()

        if not usuario or usuario["tipo"] != "admin":
            raise HTTPException(
                status_code=403,
                detail="Acesso permitido somente para administradores."
            )

        return usuario_id

    finally:
        cursor.close()
        conexao.close()


def conectar_banco():
    try:
        return mysql.connector.connect(**MYSQL_CONFIG)
    except MySQLError as erro:
        logger.warning(
            "MySQL connection unavailable (%s).",
            type(erro).__name__
        )
        raise HTTPException(
            status_code=503,
            detail=(
                "Banco de dados temporariamente indisponível. "
                "Tente novamente em instantes."
            )
        ) from erro


def gerar_protocolo():
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"FAL-{timestamp}-{secrets.token_hex(4).upper()}"


# Usuarios
@app.get("/")
def inicio():
    return {"mensagem": "API do FALAI funcionando!"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def readiness():
    conexao = conectar_banco()
    conexao.close()
    return {"status": "ok", "database": "ok"}


@app.get("/teste-banco", include_in_schema=APP_ENV != "production")
def teste_banco():
    if APP_ENV == "production":
        raise HTTPException(status_code=404, detail="Not found.")

    conexao = conectar_banco()
    conexao.close()
    return {"mensagem": "Conexão com MySQL funcionando!"}


@app.post("/usuarios")
def cadastrar_usuario(usuario: UsuarioCadastro):

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        senha_protegida = senha_hash.hash(usuario.senha)

        sql = """
            INSERT INTO usuarios (nome, email, senha_hash)
            VALUES (%s, %s, %s)
        """

        cursor.execute(sql, (
            usuario.nome,
            usuario.email,
            senha_protegida
        ))

        conexao.commit()

        return {"mensagem": "Usuário cadastrado com sucesso!"}

    except IntegrityError:
        conexao.rollback()
        raise HTTPException(
            status_code=409,
            detail="Este e-mail já está cadastrado."
        )

    finally:
        cursor.close()
        conexao.close()


@app.post("/login")
def login(usuario: UsuarioLogin):

    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        sql = """
            SELECT id, nome, email, senha_hash, tipo
            FROM usuarios
            WHERE email = %s
        """

        cursor.execute(sql, (usuario.email,))
        resultado = cursor.fetchone()

        if not resultado:
            raise HTTPException(
                status_code=401,
                detail="E-mail ou senha incorretos."
            )

        senha_valida = senha_hash.verify(
            usuario.senha,
            resultado["senha_hash"]
        )

        if not senha_valida:
            raise HTTPException(
                status_code=401,
                detail="E-mail ou senha incorretos."
            )

        token = criar_token(
            resultado["id"],
            resultado["tipo"]
        )

        return {
            "mensagem": "Login realizado com sucesso!",
            "access_token": token,
            "token_type": "bearer",
            "usuario": {
                "id": resultado["id"],
                "nome": resultado["nome"],
                "email": resultado["email"],
                "tipo": resultado["tipo"]
            }
        }

    finally:
        cursor.close()
        conexao.close()


@app.get("/me")
def usuario_logado(usuario_id: int = Depends(verificar_token)):

    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id, nome, email FROM usuarios WHERE id = %s",
            (usuario_id,)
        )

        usuario = cursor.fetchone()

        if not usuario:
            raise HTTPException(
                status_code=404,
                detail="Usuário não encontrado."
            )

        return usuario

    finally:
        cursor.close()
        conexao.close()


# Validacao das fotografias
MAX_FOTO_SIZE = 1024 * 1024
MAX_FOTO_PIXELS = 12000000

FORMATOS_FOTO = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp"
}


def validar_foto(foto: UploadFile | None):
    if foto is None:
        return None, None

    conteudo = foto.file.read(MAX_FOTO_SIZE + 1)

    if not conteudo:
        raise HTTPException(
            status_code=400,
            detail="A fotografia está vazia."
        )

    if len(conteudo) > MAX_FOTO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="A fotografia deve ter no máximo 1 MB."
        )

    try:
        with Image.open(BytesIO(conteudo)) as imagem:
            formato = imagem.format

            if formato not in FORMATOS_FOTO:
                raise HTTPException(
                    status_code=415,
                    detail="Formato de fotografia não permitido."
                )

            if imagem.width * imagem.height > MAX_FOTO_PIXELS:
                raise HTTPException(
                    status_code=400,
                    detail="A resolução da fotografia é muito alta."
                )

            imagem.verify()

        with Image.open(BytesIO(conteudo)) as imagem:
            imagem.load()

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        SyntaxError,
        Image.DecompressionBombError
    ):
        raise HTTPException(
            status_code=400,
            detail="Fotografia inválida ou corrompida."
        )

    return conteudo, FORMATOS_FOTO[formato]



# Denuncias
@app.post("/denuncias")
def cadastrar_denuncia(
    denuncia: DenunciaCadastro,
    usuario_id: int = Depends(verificar_token)
):
    return salvar_denuncia(denuncia, usuario_id)


def salvar_denuncia(
    denuncia: DenunciaCadastro,
    usuario_id: int,
    foto: bytes | None = None,
    foto_tipo: str | None = None
):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        sql = """
            INSERT INTO denuncias (
                protocolo,
                titulo,
                descricao,
                categoria,
                gravidade,
                bairro,
                endereco,
                latitude,
                longitude,
                usuario_id,
                foto,
                foto_tipo
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        for _ in range(3):
            protocolo = gerar_protocolo()
            try:
                cursor.execute(sql, (
                    protocolo,
                    denuncia.titulo,
                    denuncia.descricao,
                    denuncia.categoria,
                    denuncia.gravidade,
                    denuncia.bairro,
                    denuncia.endereco,
                    denuncia.latitude,
                    denuncia.longitude,
                    usuario_id,
                    foto,
                    foto_tipo
                ))
                conexao.commit()
                break
            except IntegrityError as erro:
                conexao.rollback()
                if erro.errno != 1062:
                    raise
        else:
            raise HTTPException(
                status_code=503,
                detail="Não foi possível gerar um protocolo único. Tente novamente."
            )

        return {
            "mensagem": "Denúncia registrada com sucesso!",
            "protocolo": protocolo
        }

    finally:
        cursor.close()
        conexao.close()

# Cadastro de denuncia com fotografia
@app.post("/denuncias/com-foto")
def cadastrar_denuncia_com_foto(
    titulo: str = Form(...),
    descricao: str = Form(...),
    categoria: str = Form(...),
    gravidade: str = Form("Média"),
    bairro: str = Form(...),
    endereco: str | None = Form(None),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    foto: UploadFile | None = File(None),
    usuario_id: int = Depends(verificar_token)
):
    try:
        denuncia = DenunciaCadastro(
            titulo=titulo,
            descricao=descricao,
            categoria=categoria,
            gravidade=gravidade,
            bairro=bairro,
            endereco=endereco,
            latitude=latitude,
            longitude=longitude
        )
    except ValidationError as erro:
        raise HTTPException(
            status_code=422,
            detail=formatar_erros_validacao(erro)
        )

    foto_bytes, foto_tipo = validar_foto(foto)

    return salvar_denuncia(
        denuncia,
        usuario_id,
        foto_bytes,
        foto_tipo
    )

@app.get("/public/denuncias")
def listar_denuncias_publicas():
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(status <> 'Resolvido'), 0) AS em_andamento,
                COALESCE(SUM(status = 'Resolvido'), 0) AS resolvidas
            FROM denuncias
            """
        )
        estatisticas = cursor.fetchone()

        cursor.execute(
            """
            SELECT
                categoria,
                gravidade,
                status,
                bairro,
                ROUND(latitude, 3) AS latitude,
                ROUND(longitude, 3) AS longitude,
                data_criacao
            FROM denuncias
            ORDER BY data_criacao DESC
            LIMIT 100
            """
        )

        return {
            "total": estatisticas["total"],
            "em_andamento": estatisticas["em_andamento"],
            "resolvidas": estatisticas["resolvidas"],
            "denuncias": cursor.fetchall()
        }

    finally:
        cursor.close()
        conexao.close()


@app.get("/admin/denuncias")
def listar_todas_denuncias(
    usuario_id: int = Depends(verificar_admin)
):
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                d.id,
                d.protocolo,
                d.titulo,
                d.descricao,
                d.categoria,
                d.gravidade,
                d.bairro,
                d.endereco,
                d.status,
                d.latitude,
                d.longitude,
                d.usuario_id,
                d.foto_tipo,
                d.data_criacao,
                u.nome AS nome_usuario,
                u.email AS email_usuario
            FROM denuncias d
            LEFT JOIN usuarios u ON d.usuario_id = u.id
            ORDER BY d.data_criacao DESC
        """

        cursor.execute(sql)
        denuncias = cursor.fetchall()

        return denuncias

    finally:
        cursor.close()
        conexao.close()


@app.patch("/admin/denuncias/{protocolo}/status")
def atualizar_status_denuncia(
    protocolo: str,
    dados: AtualizarStatus,
    usuario_id: int = Depends(verificar_admin)
):
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id FROM denuncias WHERE protocolo = %s",
            (protocolo,)
        )

        denuncia = cursor.fetchone()

        if not denuncia:
            raise HTTPException(
                status_code=404,
                detail="Denúncia não encontrada."
            )

        cursor.execute(
            "UPDATE denuncias SET status = %s WHERE protocolo = %s",
            (dados.status, protocolo)
        )

        conexao.commit()

        return {
            "mensagem": "Status atualizado com sucesso!",
            "protocolo": protocolo,
            "novo_status": dados.status
        }

    finally:
        cursor.close()
        conexao.close()


@app.get("/minhas-denuncias")
def listar_minhas_denuncias(
    usuario_id: int = Depends(verificar_token)
):
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        sql = """
            SELECT
                protocolo,
                titulo,
                descricao,
                categoria,
                gravidade,
                bairro,
                endereco,
                status,
                latitude,
                longitude,
                data_criacao
            FROM denuncias
            WHERE usuario_id = %s
            ORDER BY data_criacao DESC
        """

        cursor.execute(sql, (usuario_id,))
        denuncias = cursor.fetchall()

        return denuncias

    finally:
        cursor.close()
        conexao.close()        