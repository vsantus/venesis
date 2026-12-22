# Changelog

## 0.3.0 — em desenvolvimento
- Helena (V-05) entra como agente de atendimento e vendas consultivas, inspirada em Helena Rubinstein, com a skill `atendimento` (base de conhecimento do negócio, conversa em seis passos, tom, objeções, encaminhamento e registro). Responde só com informação aprovada; preço, desconto, contrato e cobrança ficam com o humano; mensagem para cliente externo só sai com aprovação explícita.
- `--agents` aceita `helena`; instalador gera a skill `atendimento` no OpenCode e a embute no Codex.
- Ogilvy (V-04) entra como agente de marketing, campanhas e crescimento, com a skill `marketing` (funil, métricas, briefing, plano de mídia, operação de anúncios em três fases e relatório). Ler sem pedir; alterar verba, público, campanha ou publicar só com aprovação explícita.
- `--agents` aceita `ogilvy`; instalador gera a skill `marketing` no OpenCode e a embute no Codex.
- Ogilvy ganha as skills `copywriting`, `social-media` e `conteudo`: execução de texto, presença orgânica e produção de conteúdo ficam no próprio agente, sem criar novos agentes. O instalador passa a gerar as quatro skills do Ogilvy.
- ZeroZero (V-00) entra como orquestrador: tech lead e product owner, ponto de contato com o humano. O humano (Creator) deixa de usar o código V-00.
- Nova skill `orchestration`: enquadramento, critérios de aceite, prioridade, handoff, verificação e status.
- Instalador passa a instalar ZeroZero e sua skill; `--agents` aceita `zerozero`.
- Núcleo, README e AGENTS.md atualizados para o novo fluxo.

## 0.2.0 — em desenvolvimento
- Generation 02: Turing passa a ser o único desenvolvedor, full-stack.
- Berners, Codd e o back-end viram skills `venesis-frontend`, `venesis-data` e `venesis-backend`, carregadas sob demanda.
- Instalador OpenCode gera `.opencode/skills/*/SKILL.md`; no Codex, as skills são embutidas no agente.
- Núcleo, README, agentes e integrações atualizados para o novo time.

## 0.1.0 — em desenvolvimento
- Generation 01: Berners, Turing, Uncle, Codd e Rams.
- Núcleo compartilhado, adaptadores Codex/OpenCode e instalador.
- Especificações ampliadas: competências, método, limites, colaboração e entregas.
- Workflow criativo e manifest de aprovação para Rams.
- README de apresentação, arquitetura, instalação, exemplos e roadmap.
- Armazenamento local de criativos por campanha, configuração de saída, versionamento e manifest verificável.
- Adaptador MCP local para Google Drive: OAuth 2.0 com `drive.file`, ferramentas de conexão, listagem, pastas, upload e sincronização de campanha, com testes isolados por mocks.
