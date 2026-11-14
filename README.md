# FALAI

Plataforma web de denúncias urbanas com cadastro, acompanhamento, painel administrativo e mapa.

## Requisitos

- Python 3.10 ou superior
- MySQL do WampServer em execução
- VS Code Live Server (ou servidor estático na porta `5500`)

## Preparar o banco

1. Inicie o MySQL pelo painel do WampServer.
2. No phpMyAdmin, importe `Desenvolvimento TCC FALAI\Back-end\schema.sql`. O script cria as tabelas e insere seis denúncias públicas de demonstração. Ele é destinado a uma instalação nova; faça backup antes de aplicar em um banco que já tenha tabelas/dados.
3. Crie um usuário de aplicação com uma senha forte e permissões limitadas no banco `falai`:

   ```sql
   CREATE USER 'falai_app'@'localhost' IDENTIFIED BY 'defina-uma-senha-forte';
   GRANT SELECT, INSERT, UPDATE, DELETE ON falai.* TO 'falai_app'@'localhost';
   FLUSH PRIVILEGES;
   ```

## Preparar e executar a API

No PowerShell:

```powershell
cd "Desenvolvimento TCC FALAI\Back-end"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edite `.env`: defina `MYSQL_USER=falai_app`, a senha criada no banco e gere um segredo JWT:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Cole o valor gerado em `JWT_SECRET`. Não compartilhe nem versione o `.env`.

Crie o primeiro administrador de forma interativa:

```powershell
py criar_admin.py
```

Inicie a API:

```powershell
uvicorn main:app --reload --port 8001
```

A documentação interativa da API fica em `http://127.0.0.1:8001/docs`.

## Abrir o site

Na raiz do repositório, abra `Desenvolvimento TCC FALAI\Front-end\index.html` no VS Code e inicie o Live Server na porta `5500`. O endereço da API pode ser alterado pela meta `falai-api-url` no HTML; ajuste também `CORS_ORIGINS` no `.env`.

Os registros de demonstração alimentam os totais e o mapa. Denúncias enviadas por usuários são gravadas no MySQL; cada pessoa vê as próprias denúncias, enquanto administradores podem listar e atualizar todas. As localizações públicas são aproximadas para reduzir exposição de endereço exato.
