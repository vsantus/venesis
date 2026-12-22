# Integração Google Drive (MCP local)

Servidor MCP independente que permite ao Rams enviar criativos para o Google Drive **sem substituir** o armazenamento local em `creatives/`. Compatível com OpenCode; o mesmo contrato de ferramentas poderá ser registrado no Codex posteriormente.

O servidor usa a API oficial do Drive v3, OAuth 2.0 com escopo `drive.file` e o SDK oficial do MCP para Python. Nenhuma credencial, token ou ID de pasta é embutido no repositório.

## Arquivos

| Arquivo | Função |
|---|---|
| `server.py` | Registra as cinco ferramentas MCP e executa via stdio |
| `auth.py` | OAuth 2.0, renovação de token e leitura de variáveis de ambiente |
| `core.py` | Validações puras de caminho, extensão, ID e limites (sem dependências) |
| `requirements.txt` | Dependências Python |
| `tests/` | Testes com mocks, sem rede e sem credenciais |
| `../../templates/opencode.example.json` | Modelo de configuração do OpenCode |

## Instalação (Windows)

No diretório do clone do Venesis:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r integrations\google-drive\requirements.txt
```

Use sempre o mesmo interpretador no `opencode.example.json` (o caminho para `.venv\Scripts\python.exe` é o recomendado). Sem virtualenv:

```powershell
py -3 -m pip install -r integrations\google-drive\requirements.txt
```

## Credenciais

1. No Google Cloud, use credenciais OAuth do tipo **aplicativo desktop**.
2. Baixe o JSON de credenciais e salve-o **fora do repositório**, por exemplo:

   ```text
   C:\Users\<voce>\AppData\Roaming\venesis\google-drive\credentials.json
   ```

3. Defina as variáveis de ambiente **antes de iniciar o OpenCode**. O `opencode.json` apenas referencia os nomes com `{env:NOME}`:

   | Variável | Conteúdo |
   |---|---|
   | `VENESIS_PROJECT_ROOT` | Raiz do projeto consumidor (onde fica `creatives/`) |
   | `VENESIS_GDRIVE_CREDENTIALS` | Caminho absoluto do JSON de credenciais |
   | `VENESIS_GDRIVE_TOKEN` | Caminho absoluto do `token.json` a ser criado |
   | `VENESIS_GDRIVE_FOLDER_ID` | ID da pasta autorizada no Drive |

   Por padrão, sem essas variáveis, o token fica em `%APPDATA%\venesis\google-drive\token.json` (Windows) ou `~/.config/venesis/google-drive/token.json` (POSIX). O `.gitignore` do repo cobre cópias acidentais, mas a origem deve ficar fora do clone.

### Sobre o escopo `drive.file`

Com `drive.file`, o aplicativo acessa arquivos que **ele próprio criou** ou que foram abertos por ele. Uma pasta criada manualmente no Drive pode não aparecer para o aplicativo. O fluxo recomendado é:

1. Configure `VENESIS_GDRIVE_FOLDER_ID` com o ID da sua pasta e rode `drive_check_connection`.
2. Se retornar `403`/`404`, use `drive_create_folder` **sem `parent_id`** para criar uma pasta de propriedade do aplicativo.
3. Copie o `folder.id` retornado para `VENESIS_GDRIVE_FOLDER_ID` e rode `drive_check_connection` novamente.
4. Alternativa futura: selecionar a pasta existente com o Google Picker (folder selection) usando o mesmo token `drive.file`. Isso ainda **não está implementado** neste servidor.

Não ampliamos o escopo automaticamente. Se você decidir autorizar `drive` (acesso amplo), faça isso de forma explícita no Google Cloud e comunique a mudança; o código permanece em `drive.file`. O campo `isAppAuthorized` devolvido por `drive_check_connection` ajuda a diagnosticar se a pasta pertence ao app.

## Configuração do OpenCode

Defina as variáveis no PowerShell e inicie o OpenCode **no mesmo terminal**:

```powershell
$env:VENESIS_PROJECT_ROOT = "C:\Users\<voce>\projetos\venesis"
$env:VENESIS_GDRIVE_CREDENTIALS = "C:\Users\<voce>\AppData\Roaming\venesis\google-drive\credentials.json"
$env:VENESIS_GDRIVE_TOKEN = "C:\Users\<voce>\AppData\Roaming\venesis\google-drive\token.json"
$env:VENESIS_GDRIVE_FOLDER_ID = "<ID_DA_PASTA_AUTORIZADA>"
```

Para persistir, use `setx VENESIS_GDRIVE_FOLDER_ID "<ID>"` (novos terminais herdam). Nunca coloque token ou ID no repositório.

Copie `templates/opencode.example.json` para `opencode.json` na raiz do projeto e ajuste apenas `command`/`cwd`. O servidor fica sob `mcp.servers`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "venesis-drive": {
        "type": "local",
        "command": [
          "C:/Users/<voce>/projetos/venesis/.venv/Scripts/python.exe",
          "C:/Users/<voce>/projetos/venesis/integrations/google-drive/server.py"
        ],
        "cwd": "C:/Users/<voce>/projetos/venesis",
        "environment": {
          "VENESIS_PROJECT_ROOT": "{env:VENESIS_PROJECT_ROOT}",
          "VENESIS_GDRIVE_CREDENTIALS": "{env:VENESIS_GDRIVE_CREDENTIALS}",
          "VENESIS_GDRIVE_TOKEN": "{env:VENESIS_GDRIVE_TOKEN}",
          "VENESIS_GDRIVE_FOLDER_ID": "{env:VENESIS_GDRIVE_FOLDER_ID}"
        }
      }
    }
  }
}
```

Use `/` ou `\\` em caminhos JSON do Windows. Se já existir um `opencode.json`, **mescle** `mcp.servers.venesis-drive` em vez de substituir o arquivo. Nada é alterado automaticamente.

Documentação: https://v2.opencode.ai/docs/mcp-servers

### Aplicativo desktop (sem terminal)

O app desktop **não herda** variáveis digitadas num PowerShell. Para esse caso, use `{file:...}` no lugar de `{env:...}`. O OpenCode substitui o valor pelo conteúdo do arquivo, que deve ficar **fora do repositório**:

```jsonc
"environment": {
  "VENESIS_PROJECT_ROOT": "{file:~/AppData/Roaming/venesis/google-drive/project-root.txt}",
  "VENESIS_GDRIVE_CREDENTIALS": "{file:~/AppData/Roaming/venesis/google-drive/credentials-path.txt}",
  "VENESIS_GDRIVE_TOKEN": "{file:~/AppData/Roaming/venesis/google-drive/token-path.txt}",
  "VENESIS_GDRIVE_FOLDER_ID": "{file:~/AppData/Roaming/venesis/google-drive/folder-id.txt}"
}
```

Crie `%APPDATA%\venesis\google-drive\` e, no Bloco de Notas, quatro arquivos com **apenas o valor**, sem aspas e sem quebra de linha final:

| Arquivo | Conteúdo |
|---|---|
| `project-root.txt` | raiz do projeto consumidor, ex.: `C:\Users\<voce>\OneDrive\Desktop\criativos` |
| `credentials-path.txt` | caminho absoluto do `credentials.json` |
| `token-path.txt` | caminho absoluto do `token.json` (o arquivo pode não existir ainda) |
| `folder-id.txt` | o ID da pasta autorizada, digitado por você |

Se `~/` não for resolvido no seu Windows, use o caminho absoluto com `/` em `{file:C:/Users/<voce>/AppData/Roaming/...}`. Depois de editar os arquivos, rode `/reload` no app (a config é recarregada sozinha, mas arquivos referenciados podem exigir reload explícito) e `/mcps` para confirmar a conexão. Com Code Mode, a ferramenta aparece como `venesis_drive.drive_check_connection`.

## Primeira autenticação e validação

1. Reinicie o OpenCode para carregar o servidor MCP.
2. Peça ao agente principal: `use a ferramenta drive_check_connection`.
3. O navegador abrirá para autorização; aprove o acesso ao Drive com a conta correta.
4. O `token.json` será gravado no caminho configurado e renovado automaticamente quando possível.
5. Confirme: `drive_check_connection` com `interactive=false` deve devolver `ok: true`, o nome da pasta e a quantidade de itens legíveis.

Teste isolado pela linha de comando (sem servidor MCP):

```powershell
$env:VENESIS_PROJECT_ROOT = "C:\Users\<voce>\projetos\venesis"
$env:VENESIS_GDRIVE_CREDENTIALS = "C:\Users\<voce>\AppData\Roaming\venesis\google-drive\credentials.json"
$env:VENESIS_GDRIVE_TOKEN = "C:\Users\<voce>\AppData\Roaming\venesis\google-drive\token.json"
$env:VENESIS_GDRIVE_FOLDER_ID = "<ID_DA_PASTA_AUTORIZADA>"
.\.venv\Scripts\python -c "import sys; sys.path.insert(0,'integrations/google-drive'); import auth; auth.authorize_interactive(); print(auth.describe_target())"
```

## Ferramentas MCP

| Ferramenta | O que faz |
|---|---|
| `drive_check_connection` | Autentica (opcionalmente no navegador) e verifica leitura da pasta autorizada |
| `drive_list_files` | Lista filhos da pasta autorizada, com paginação |
| `drive_create_folder` | Cria subpasta dentro da pasta autorizada; sem `parent_id`, cria no raiz do Drive |
| `drive_upload_file` | Envia um arquivo de `creatives/`; duplicatas idênticas são ignoradas |
| `drive_sync_campaign` | Espelha uma campanha local completa e devolve os links |

Argumentos principais:

- `drive_sync_campaign(campaign_path, remote_root_id=None, include_sources=True)`: `campaign_path` é relativo a `creatives/`, por exemplo `instagram/2026/11/campanha-teste`.
- `drive_upload_file(local_path, folder_id=None)`: `local_path` é relativo a `creatives/`.
- `drive_list_files(folder_id=None, page_size=100, page_token=None)`.

## Uso pelo Rams

Depois de produzir e validar os criativos localmente:

```text
Use o subagente `rams` para sincronizar a campanha instagram/2026/11/campanha-teste
com o Google Drive. Confirme o manifest e os arquivos locais, chame
drive_check_connection e drive_sync_campaign, e informe os links. Não aprove,
não publique e não remova nada do Drive.
```

O Rams deve:

1. manter os arquivos locais em `creatives/`;
2. validar existência, dimensões e `manifest.json`;
3. sincronizar somente após autorização e com `drive_check_connection` OK;
4. preservar `<canal>/<AAAA>/<MM>/<campanha>/` no Drive;
5. enviar imagens, fontes editáveis, `caption.md` e `manifest.json`;
6. informar os `webViewLink` retornados;
7. reexecutar sem duplicar e sem sobrescrever — versões novas usam sufixo `v002`;
8. manter o status como `draft`/`review` até sua aprovação explícita.

**Importante:** sincronizar não é aprovar. O upload não altera `approval_status`, não publica no Instagram e não modifica permissões de compartilhamento.

## Segurança

- Só aceita caminhos relativos dentro de `creatives/`; rejeita absolutos, `..`, unidades/UNC, symlinks que escapam e arquivos acima de 100 MiB.
- Allowlist de extensões: `png`, `jpg`, `jpeg`, `webp`, `gif`, `svg`, `html`, `md`, `txt`, `json`, `pdf`, `fig`, `ai`, `psd`, `sketch`.
- IDs remotos são validados antes de entrar em consultas; toda operação verifica a cadeia de pastas até a raiz autorizada.
- Não há ferramenta de exclusão, atualização de arquivo ou alteração de permissões.
- Nunca sobrescreve: se o nome existe com hash diferente, devolve `conflict` e sugere nova versão.
- Erros de autenticação, permissão, cota e conexão são convertidos em mensagens acionáveis; tokens nunca aparecem em logs.

## Testes locais (sem credenciais e sem rede)

```powershell
py -3 -m unittest discover -s integrations\google-drive\tests -v
```

Os testes usam fakes da API e cobrem validação de caminhos, contenção remota, deduplicidade, não sobrescrita, espelhamento de campanha e mapeamento de erros. **Nenhum teste simula uma conexão bem-sucedida com o Drive** nem afirma que credenciais são válidas.

## Solução de problemas

| Sintoma | Causa provável | Ação |
|---|---|---|
| `ModuleNotFoundError: mcp` / `googleapiclient` | Interpretador errado | Use o Python do `.venv` no `command` do `opencode.json` |
| `VENESIS_GDRIVE_FOLDER_ID` não configurado | Variável ausente no ambiente do MCP | Ajuste `environment` e reinicie o OpenCode |
| `403` ou `404` em `drive_check_connection` | Pasta criada fora do app com `drive.file` | Crie pasta com `drive_create_folder` sem `parent_id` e atualize o ID |
| Token expirado e renovação falha | Consentimento revogado | Remova o `token.json` e rode `drive_check_connection` novamente |
| `429` / `5xx` | Cota ou indisponibilidade temporária | Aguarde e reexecute; a deduplicidade evita duplicatas |
| `conflict` no upload | Nome igual com conteúdo diferente | Crie nova versão (`v002`) em vez de sobrescrever |
| Arquivo rejeitado | Extensão, tamanho ou caminho fora de `creatives/` | Corrija o caminho relativo ou o formato |
