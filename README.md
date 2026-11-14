# FALAI

Plataforma web de denúncias urbanas.

## Executar localmente

1. Crie o banco MySQL `falai` e as tabelas `usuarios` e `denuncias` usadas pelo backend.
2. No PowerShell, configure o backend:

   ```powershell
   cd "Desenvolvimento TCC FALAI\Back-end"
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```

3. Edite o arquivo `.env` criado no diretório `Back-end` com o usuário/senha do MySQL e gere um segredo JWT forte:

   ```powershell
   py -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Cole o valor em `JWT_SECRET`. O usuário MySQL precisa ter permissões no banco `falai`.
4. Inicie a API na porta esperada pelo frontend:

   ```powershell
   uvicorn main:app --reload --port 8001
   ```

5. Na raiz do projeto, abra `Front-end\index.html` no VS Code e inicie um servidor local na porta `5500` (por exemplo, Live Server). Se a API estiver em outro endereço, altere a meta `falai-api-url` no HTML e ajuste `CORS_ORIGINS` no `.env`.

O formulário de denúncias e a consulta de protocolos exigem uma conta. A busca mostra apenas denúncias pertencentes ao usuário autenticado. Não publique o arquivo `.env`.
