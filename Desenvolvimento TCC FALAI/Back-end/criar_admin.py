from getpass import getpass

import main
from mysql.connector import IntegrityError


def criar_admin():
    email = input("E-mail do administrador: ").strip().lower()
    conexao = main.conectar_banco()
    cursor = conexao.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id, tipo FROM usuarios WHERE email = %s",
            (email,)
        )
        usuario = cursor.fetchone()

        if usuario:
            if usuario["tipo"] == "admin":
                print("Este usuário já é administrador.")
                return

            confirmar = input(
                "Esse e-mail já existe. Promover para administrador? [s/N] "
            ).strip().lower()
            if confirmar != "s":
                print("Operação cancelada.")
                return

            cursor.execute(
                "UPDATE usuarios SET tipo = 'admin' WHERE id = %s",
                (usuario["id"],)
            )
            conexao.commit()
            print("Usuário promovido a administrador.")
            return

        nome = input("Nome do administrador: ").strip()
        senha = getpass("Senha (mínimo 12 caracteres): ")
        confirmacao = getpass("Confirme a senha: ")

        if len(senha) < 12:
            raise ValueError("A senha precisa ter pelo menos 12 caracteres.")
        if senha != confirmacao:
            raise ValueError("As senhas não conferem.")
        if not nome or not email:
            raise ValueError("Nome e e-mail são obrigatórios.")

        cursor.execute(
            """
            INSERT INTO usuarios (nome, email, senha_hash, tipo)
            VALUES (%s, %s, %s, 'admin')
            """,
            (nome, email, main.senha_hash.hash(senha))
        )
        conexao.commit()
        print("Administrador criado.")
    except IntegrityError as erro:
        conexao.rollback()
        if erro.errno == 1062:
            raise ValueError("Já existe uma conta com esse e-mail.") from erro
        raise
    finally:
        cursor.close()
        conexao.close()


if __name__ == "__main__":
    criar_admin()
