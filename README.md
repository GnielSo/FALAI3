# FALAI

Plataforma web de denúncias urbanas com cadastro, acompanhamento, painel administrativo e mapa.

## Estrutura do projeto

- `Desenvolvimento TCC FALAI/Front-end/index.html`: interface web estática e integração com a API.
- `Desenvolvimento TCC FALAI/Back-end/main.py`: API FastAPI e regras de autenticação e denúncias.
- `Desenvolvimento TCC FALAI/Back-end/criar_admin.py`: criação ou promoção de administradores.
- `Desenvolvimento TCC FALAI/Back-end/schema.sql`: estrutura limpa do banco MySQL, sem dados fictícios.
- `Desenvolvimento TCC FALAI/Back-end/.env.example`: modelo das variáveis de ambiente da API.
- `scripts/build-demo.js`: gera a versão estática de demonstração em `dist/`.

## Requisitos

- Python 3.10 ou superior
- MySQL do WampServer em execução
- VS Code Live Server (ou servidor estático na porta `5500`)

## Preparar o banco

1. Inicie o MySQL pelo painel do WampServer.
2. No phpMyAdmin, importe `Desenvolvimento TCC FALAI\Back-end\schema.sql`. O script cria o banco e as tabelas sem inserir dados fictícios. Ele é destinado a uma instalação nova; faça backup antes de aplicar em um banco que já tenha tabelas/dados.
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

Denúncias enviadas por usuários são gravadas no MySQL; cada pessoa vê as próprias denúncias, enquanto administradores podem listar e atualizar todas. As localizações públicas são aproximadas para reduzir exposição de endereço exato.

## Demonstração pública estática

O build de demonstração mostra ocorrências fictícias no mapa e nos totais, sem conectar à API ou ao MySQL. As abas de registro e protocolo permitem testar o fluxo com dados fictícios; novos registros ficam salvos somente no navegador utilizado e não são enviados a um serviço nem compartilhados com outros visitantes. Login, criação de contas e painel administrativo continuam desativados. Não use dados pessoais ou denúncias reais nessa demonstração.

Para gerar os arquivos estáticos, na raiz do repositório:

```powershell
node scripts/build-demo.js
```

O resultado fica em `dist\`. Não use esse comando para publicar o sistema conectado: ele troca intencionalmente o modo do site para demonstração.

O Worker atualmente acessível em `https://falai3.geniel-freitas04.workers.dev` serve a versão de demonstração, com `falai-mode=demo` e a URL local `http://127.0.0.1:8001`. Ele não está conectado à API nem apto a receber relatos reais.

**Segurança:** a integração GitHub do provedor recebe acesso ao código do repositório. Não informe senhas ou tokens no chat nem os inclua no build; esta demonstração não precisa de segredos. Não habilite cadastro real nem publique dados de cidadãos nessa versão estática.

O mapa carrega a biblioteca Leaflet do unpkg e os blocos cartográficos do OpenStreetMap; ao visualizar o mapa, o navegador do visitante faz requisições a esses serviços. Antes de coletar relatos reais, publique também um aviso de privacidade e defina regras de retenção e atendimento dos dados.

## Preparar publicação conectada

O repositório está na branch `main`, sincronizada com `origin/main`, e o Worker público é `falai3`. A versão atualmente publicada continua em modo demonstração; não foi alterada. Não há serviço Railway criado nem integração Git do Cloudflare confirmada. As alterações deste guia e do código são locais e ainda não foram enviadas ao GitHub.

### Limites da Railway Free

A opção aprovada para preparação é somente o plano Free:

- US$ 0 por mês, sem cartão, com US$ 1 mensal de uso incluído. Não há cobrança após o limite: os serviços param até o próximo ciclo ou upgrade.
- Até 1 projeto e 3 serviços; API e MySQL usam 2 serviços.
- Até 0,5 GB de RAM e 1 vCPU por serviço; apenas 1 volume de 0,5 GB por workspace. O volume MySQL consome esse limite.
- Serviços e bancos dormem após 5–10 minutos sem tráfego de saída. O primeiro acesso pode demorar ou receber 502; o frontend agora mostra uma mensagem amigável e orienta conferir registros antes de reenviar.
- O MySQL Free é de nó único, sem alta disponibilidade. O domínio `*.up.railway.app` é fornecido; não conte com domínio personalizado ou cron no Free.
- US$ 1 não garante que os dois serviços fiquem ativos o mês inteiro. Como referência, 100 MB de RAM mantidos ativos continuamente consomem aproximadamente esse valor. Monitore o uso; ao acabar, a API e o banco param, mas os arquivos dos volumes são mantidos.

Contas novas começam por um teste gratuito de 30 dias, sem cartão, com crédito único de US$ 5. Não escolha Hobby/Pro nem informe cartão. Depois do teste, selecione Free; a Railway informa que volumes criados no Trial podem ser removidos 30 dias após o fim dos créditos. Antes disso, baixe uma cópia dos dados e confirme que o workspace está no Free. Se o painel solicitar pagamento ou upgrade em qualquer etapa, pare.

Fontes oficiais: [Free plan](https://docs.railway.com/pricing/free-plan), [preços e limites](https://docs.railway.com/pricing/plans), [MySQL](https://docs.railway.com/databases/mysql) e [rede privada](https://docs.railway.com/networking/private-networking).

### Configuração manual da API e do MySQL

Nenhum serviço foi criado, iniciado ou implantado. Para fazer a configuração, será necessário primeiro autorizar separadamente o commit/push dos arquivos locais; sem isso, a Railway não consegue obter o `Dockerfile` e as alterações da API. Não use dados locais de teste.

1. Crie ou acesse uma conta Railway sem adicionar método de pagamento. Verifique que o workspace está no Free antes de continuar. Em conta nova, respeite o prazo do Trial descrito acima e não faça upgrade.
2. Depois da autorização para enviar o código, crie um projeto e adicione um serviço a partir do GitHub `GnielSo/FALAI3`, branch `main`. Configure o diretório raiz como `Desenvolvimento TCC FALAI/Back-end`; a Railway deverá usar o `Dockerfile` desse diretório. Não altere a configuração do Cloudflare.
3. No mesmo projeto e ambiente, adicione o template MySQL mantido pela Railway. Confirme que existe um volume persistente montado em `/var/lib/mysql` e que o projeto continua no Free. **Não** crie TCP Proxy nem habilite acesso público ao MySQL.
4. Antes de criar tabelas, conecte ao MySQL por túnel SSH privado. Instale a Railway CLI (`npm install --global @railway/cli`), execute `railway login` e `railway link` para vincular projeto/ambiente. `railway connect "<nome do serviço MySQL>" --ssh` usa o cliente `mysql` local; ele não está no PATH deste computador. Como alternativa, execute `railway connect "<nome do serviço MySQL>" --tunnel-only --ssh` e conecte MySQL Workbench ou outra ferramenta gratuita ao endereço/porta local do túnel; mantenha o túnel aberto. Não crie TCP Proxy nem cole credenciais em mensagens ou no Git.
5. Se o banco `falai` ainda não existir, crie-o com `CREATE DATABASE IF NOT EXISTS falai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`. Em seguida, confirme que está vazio (`SHOW TABLES FROM falai;`). Se houver tabelas ou dados, pare e não aplique o esquema. Gere uma senha forte localmente (`py -c "import secrets; print(secrets.token_urlsafe(32))"`), crie o usuário dedicado e guarde a senha apenas no gerenciador de segredos:

   ```sql
   CREATE USER 'falai_app'@'%' IDENTIFIED BY '<senha-forte-nova>';
   GRANT SELECT, INSERT, UPDATE, DELETE ON falai.* TO 'falai_app'@'%';
   ```

   Aplique o conteúdo de `Desenvolvimento TCC FALAI/Back-end/schema.sql` somente depois de confirmar que `falai` está vazio. O esquema não apaga tabelas nem inclui registros fictícios. Não migre contas ou ocorrências do MySQL local. Guarde a senha apenas no gerenciador de segredos do serviço.
6. No serviço da API, configure **Variables**. Troque `MySQL` nos exemplos pelo nome exato do serviço:

   | Variável | Valor |
   | --- | --- |
   | `APP_ENV` | `production` |
   | `JWT_SECRET` | Segredo novo, gerado localmente por `py -c "import secrets; print(secrets.token_urlsafe(48))"` |
   | `MYSQL_HOST` | `${{ MySQL.MYSQLHOST }}` (referência Railway privada) |
   | `MYSQL_PORT` | `${{ MySQL.MYSQLPORT }}` |
   | `MYSQL_USER` | `falai_app` |
   | `MYSQL_PASSWORD` | Senha definida ao criar o usuário |
   | `MYSQL_DATABASE` | `falai` |
   | `CORS_ORIGINS` | `https://falai3.geniel-freitas04.workers.dev` |

   Crie `JWT_SECRET` e `MYSQL_PASSWORD` diretamente no painel, nunca em código ou no build. Use as referências de serviço para host e porta; não use `MYSQL_PUBLIC_URL`. Deixe `PORT` para a Railway: o `Dockerfile` inicia Uvicorn em `0.0.0.0:$PORT`. A Railway fornece HTTPS no domínio público da API.
7. Configure o health check do serviço como `/health`. Esse endpoint só confirma que a API está ativa. `/ready` testa também uma conexão MySQL e responde 503 se o banco estiver indisponível. Em `APP_ENV=production`, `/teste-banco` é 404 e não aparece no OpenAPI.
8. Após confirmar `/health` e `/ready`, crie um administrador de forma interativa dentro do serviço da API (`python criar_admin.py` via Railway SSH). Não reutilize a conta root do MySQL na aplicação.

### Backups e recuperação sem plano pago

O MySQL Free não tem alta disponibilidade. Ative apenas recursos que o painel permitir sem upgrade e confira sempre o uso incluído:

- No volume MySQL, abra **Backups** e configure uma cópia semanal se a opção estiver disponível no Free. Backups são incrementais, mas o armazenamento é cobrado pelo uso de volume e consome o mesmo crédito mensal de US$ 1. Se o painel pedir upgrade/pagamento, cancele. Ao esgotar a cota, os serviços param. Evite ativar point-in-time recovery, que não é necessário para esse piloto.
- Os snapshots ficam no mesmo projeto/ambiente. A restauração cria um volume restaurado e uma alteração para revisar antes de aplicar; não apague o volume anterior até validar a recuperação. O limite Free de um volume pode impedir manter cópias adicionais: se a Railway bloquear a restauração ou pedir upgrade, pare e não remova o volume original.
- Faça também exportações periódicas para arquivo local por túnel SSH privado (`railway connect ... --tunnel-only --ssh`) usando MySQL Workbench ou outra ferramenta gratuita. Armazene a cópia fora do repositório, de preferência em disco criptografado e sem sincronização automática. Teste a leitura/importação em uma instância local vazia; não restaure sobre o banco ativo sem uma cópia de segurança anterior.

Isso reduz o risco para testes, mas não equivale a backup independente/gerenciado nem a SLA. Não use essa configuração para receber denúncias reais sensíveis antes de validar restauração, política de privacidade, retenção e disponibilidade.

### Testes manuais após a configuração

Esses testes dependem de a pessoa responsável criar os serviços e autorizar o deploy; ainda não foram executados na Railway:

1. Acesse o domínio HTTPS da API: `/health` deve responder 200. Depois consulte `/ready`; 200 confirma também a conexão MySQL. Se estiver dormindo, aguarde e tente novamente.
2. Faça cadastro/login com uma conta identificada como teste, envie uma ocorrência claramente fictícia e confirme o protocolo. Consulte a linha no MySQL por túnel privado.
3. Reinicie somente a API; confirme login, consulta da ocorrência e persistência no banco após o reinício.
4. Verifique que `/teste-banco` retorna 404, que alteração de status sem autenticação é recusada e que somente administrador pode alterar status. Confirme que `/public/denuncias` retorna apenas categoria, gravidade, status, bairro, coordenadas aproximadas e data.
5. Após os testes, remova somente os registros identificados de teste por uma sessão MySQL administrativa e confirme que não restaram. A API não tem rota de exclusão.
6. Monitore **Usage** da Railway e o espaço do volume durante os testes. Não configure ping/monitoramento que mantenha os serviços acordados: isso consumiria a cota.

### Frontend Cloudflare — manter publicação atual

O frontend atualmente publicado continua como demonstração. O fonte local `Desenvolvimento TCC FALAI/Front-end/index.html` está em modo API com endereço de loopback para desenvolvimento. A mensagem para indisponibilidade está preparada, mas a versão publicada não muda sem build e deploy.

Depois que a API tiver domínio HTTPS e os testes acima passarem, a conexão do frontend requer outra autorização de publicação:

1. Configure `CORS_ORIGINS` no backend com a origem exata do Worker, sem barra final.
2. No ambiente local, defina `FALAI_API_URL` como a origem HTTPS da API Railway e execute `node scripts/build-production.js`. Esse build mantém o modo API e gera `dist/index.html`; não execute `scripts/build-demo.js` para essa publicação.
3. Confirme no Cloudflare que o Worker `falai3` realmente usa este repositório/branch e o build de `dist/`. `wrangler.jsonc` foi preparado localmente, mas a configuração Git existente do painel ainda não foi confirmada.
4. Valide primeiro em preview. Não faça commit, push, deploy nem promova a versão de produção sem autorização explícita. A publicação atual permanece intacta até essa validação e aprovação.
