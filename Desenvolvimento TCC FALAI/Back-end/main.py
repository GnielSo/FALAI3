from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
import mysql.connector
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field
from mysql.connector import IntegrityError
import os
import jwt
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv


app = FastAPI()

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DATABASE", "falai"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
}
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500"
    ).split(",")
    if origin.strip()
]

if not JWT_SECRET:
    raise RuntimeError("Configure JWT_SECRET no arquivo .env ou no ambiente.")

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


class UsuarioCadastro(BaseModel):
    nome: str
    email: EmailStr
    senha: str = Field(min_length=8)

senha_hash = PasswordHash.recommended()
security = HTTPBearer()

class UsuarioLogin(BaseModel):
    email: EmailStr
    senha: str

class DenunciaCadastro(BaseModel):
    titulo: str
    descricao: str
    categoria: str
    gravidade: str = "Média"
    latitude: float | None = None
    longitude: float | None = None

class AtualizarStatus(BaseModel):
    status: str    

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
    return mysql.connector.connect(**MYSQL_CONFIG)

@app.get("/")
def inicio():
    return {"mensagem": "API do FALAI funcionando!"}

@app.get("/teste-banco")
def teste_banco():
    conexao = conectar_banco()
    conexao.close()
    return {"mensagem": "Conexão com MySQL funcionando!"}

    
    #cadastrar_usuario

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

@app.post("/denuncias")
def cadastrar_denuncia(
    denuncia: DenunciaCadastro,
    usuario_id: int = Depends(verificar_token)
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
                latitude,
                longitude,
                usuario_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """

        protocolo = f"FAL-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        cursor.execute(sql, (
            protocolo,
            denuncia.titulo,
            denuncia.descricao,
            denuncia.categoria,
            denuncia.gravidade,
            denuncia.latitude,
            denuncia.longitude,
            usuario_id
        ))

        conexao.commit()

        return {
            "mensagem": "Denúncia registrada com sucesso!",
            "protocolo": protocolo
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
                d.*,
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
    # Status permitidos no sistema
    status_permitidos = [
        "Registrado",
        "Validado",
        "Em Atendimento",
        "Resolvido"
    ]

    if dados.status not in status_permitidos:
        raise HTTPException(
            status_code=400,
            detail="Status inválido."
        )

    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        # Verifica se a denúncia existe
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

        # Atualiza o status no banco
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