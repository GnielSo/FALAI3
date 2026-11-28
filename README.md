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

## Demonstração pública estática

O build de demonstração mostra ocorrências fictícias no mapa e nos totais, sem conectar à API ou ao MySQL. As abas de registro e protocolo permitem testar o fluxo com dados fictícios; novos registros ficam salvos somente no navegador utilizado e não são enviados a um serviço nem compartilhados com outros visitantes. Login, criação de contas e painel administrativo continuam desativados. Não use dados pessoais ou denúncias reais nessa demonstração.

Para gerar os arquivos estáticos, na raiz do repositório:

```powershell
node scripts/build-demo.js
```

O resultado fica em `dist\`. Para publicar essa demonstração mantendo o repositório privado, uma opção é Cloudflare Pages:

1. Entre na sua conta Cloudflare e crie um projeto Pages conectado ao GitHub.
2. Autorize acesso somente ao repositório `GnielSo/FALAI3`, se a tela permitir selecionar repositórios.
3. Configure a branch `main`, o comando de build `node scripts/build-demo.js`, a pasta de saída `dist` e a variável `NODE_VERSION=22`.
4. Após o deploy, confira a URL `*.pages.dev`: ela deve mostrar o aviso de demonstração. O envio de registros deve gerar um protocolo `FAL-DEMO-*` e funcionar sem chamar a API.

**Segurança:** a integração GitHub do provedor recebe acesso ao código do repositório. Não informe senhas ou tokens no chat nem os inclua no build; esta demonstração não precisa de segredos. Não habilite cadastro real nem publique dados de cidadãos nessa versão estática.

O mapa carrega a biblioteca Leaflet do unpkg e os blocos cartográficos do OpenStreetMap; ao visualizar o mapa, o navegador do visitante faz requisições a esses serviços. Antes de coletar relatos reais, publique também um aviso de privacidade e defina regras de retenção e atendimento dos dados.

## Publicação com cadastro e denúncias reais

O site pode ser navegado sem login. Ao clicar em **Registrar**, visitantes sem sessão são encaminhados ao login/cadastro do FALAI; a API já exige token para gravar uma denúncia. Cloudflare Pages hospeda somente o frontend: o backend FastAPI e o MySQL precisam de hospedagem própria, com URL HTTPS, CORS restrito ao domínio do site e segredos configurados no painel do provedor. O build `scripts/build-demo.js` é somente leitura e não deve ser usado para essa publicação conectada.

Ainda não há uma URL pública de API nem um banco de produção configurados. Não habilite recebimento de relatos reais até que API, MySQL, política de privacidade, backups e testes de persistência estejam prontos.
