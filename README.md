<div align="center">

# VENESIS

**One origin. Multiple minds.**

A collective of specialized AI agents for software engineering and creative direction.

![Status](https://img.shields.io/badge/status-development-555555)
![Generation](https://img.shields.io/badge/generation-02-24292f)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Platforms](https://img.shields.io/badge/platforms-Codex%20%7C%20OpenCode-24292f)

[Visão geral](#visão-geral) · [Agentes](#generation-02) · [Instalação](#instalação) · [Arquitetura](#arquitetura)

</div>

## Visão geral

Venesis é um ecossistema reutilizável de agentes de IA especializados, criado por [vsantus](https://github.com/vsantus). Seu nome combina a identidade do criador com a ideia de gênese: uma origem, múltiplas inteligências e especialidades complementares.

O projeto transforma a experiência de um time multidisciplinar em definições portáveis, com personalidade, competências, limites operacionais e protocolos compartilhados. A origem técnica está nos agentes do Maranata System; o Venesis é independente de produto e stack.

- **Especialização:** um orquestrador, um desenvolvedor full-stack com três skills de engenharia, marketing, atendimento e vendas consultivas, qualidade e direção criativa.
- **Portabilidade:** uma fonte de instruções, adaptadores para Codex e OpenCode.
- **Contexto:** cada projeto mantém suas regras, arquitetura e ferramentas.
- **Colaboração:** handoffs e revisão transversal, quando a plataforma suporta delegação.
- **Controle:** ações externas e sensíveis dependem de autorização; validações devem ser verificáveis.

## Generation 02

- **V-00 [ZeroZero](agents/zerozero/instructions.md)** — Orchestration, Product & Delivery.
- **V-01 [Turing](agents/turing/instructions.md)** — Full-stack Engineering.
- **V-02 [Uncle](agents/uncle/instructions.md)** — QA & Software Quality.
- **V-03 [Rams](agents/rams/instructions.md)** — Design & Creative Direction.
- **V-04 [Ogilvy](agents/ogilvy/instructions.md)** — Marketing, Campaigns & Growth.
- **V-05 [Helena](agents/helena/instructions.md)** — Customer Service & Consultative Sales.

**ZeroZero** — tech lead e product owner. É o ponto de contato com o humano: transforma intenção em escopo, critérios de aceite e prioridade, escolhe o dono de cada parte, revisa a entrega e reporta em linguagem simples. Carrega a skill [orchestration](skills/orchestration.md) antes de planejar, delegar ou revisar.

**Turing** — um único desenvolvedor responsável por interface, serviços e dados. Carrega a skill da camada antes de alterar código dela:

| Skill | Camada |
|---|---|
| [venesis-backend](skills/venesis-backend.md) | APIs, domínio, autorização, integrações, resiliência |
| [venesis-frontend](skills/venesis-frontend.md) | interfaces, estado, acessibilidade, performance e design systems |
| [venesis-data](skills/venesis-data.md) | modelagem, migrations, transações, consultas e pipelines |

**Uncle** — testes, code review, SOLID, TDD, regressões e qualidade baseada em risco.

**Rams** — UX/UI, branding, direção de arte, criativos e esteiras de conteúdo social.

**Ogilvy** — marketing, campanhas e crescimento. Define público, oferta, canal, verba e métrica, monta o plano de mídia, mede o retorno e conduz o relacionamento com publicadores. Estratégia, copy, social media e conteúdo são frentes dele, carregadas sob demanda. Lê dados de anúncios sem pedir e só altera campanha, verba ou publicação com aprovação explícita do humano. A peça criativa vem do Rams a partir do briefing dele.

| Skill | Uso |
|---|---|
| [marketing](skills/marketing.md) | funil, métricas, briefing, plano de mídia, operação de anúncios, relatório |
| [copywriting](skills/copywriting.md) | headline, anúncio, e-mail, roteiro, CTA, prova verificável e teste A/B |
| [social-media](skills/social-media.md) | calendário editorial, pilares, formatos por rede, comunidade e engajamento |
| [conteudo](skills/conteudo.md) | pauta, roteiro, storyboard, briefing de produção, direitos e acervo |

**Helena** — atendimento e vendas consultivas, inspirada em Helena Rubinstein. É a primeira pessoa que o cliente encontra: acolhe, entende a necessidade, tira dúvidas só com informação aprovada sobre o negócio, apresenta valor sem pressão, trata objeção com honestidade e conduz a um próximo passo claro. Preço, desconto, contrato, fechamento e cobrança continuam com o humano; mensagem para cliente externo só sai com aprovação explícita. Carrega a skill [atendimento](skills/atendimento.md), com base de conhecimento do negócio, estrutura de conversa, roteiros, tabela de objeções e registro.

| Skill | Uso |
|---|---|
| [atendimento](skills/atendimento.md) | base do negócio, conversa em seis passos, tom, objeções, follow-up e registro |

## Arquitetura

```mermaid
flowchart TD
    U["Creator · humano"] <--> Z["ZeroZero · orquestração"]
    C["Venesis Core"] --> Z
    C --> T["Turing · full-stack"]
    C --> Q["Uncle · QA"]
    C --> R["Rams · design"]
    C --> O["Ogilvy · marketing"]
    C --> H["Helena · atendimento e vendas"]
    Z --> T
    Z --> Q
    Z --> R
    Z --> O
    Z --> H
    U <--> H
    R --> O
    O --> T
    T --> S["Skills · backend, frontend, data"]
    T --> I["Installer / adapters"]
    Q --> I
    R --> I
    I --> X["Codex · TOML"]
    I --> Y["OpenCode · Markdown + Skills"]
    X --> Z
    Y --> Z
    P["Project context"] --> Z
```

As fontes em `agents/`, `core/` e `skills/` são compiladas pelo instalador em instruções autocontidas. No OpenCode, as skills de engenharia do Turing viram arquivos em `.opencode/skills/` e são carregadas sob demanda; no Codex, que não carrega skills, o conteúdo delas é embutido no próprio agente. Não é necessário manter duas versões de cada persona. O host é responsável pela execução e pela delegação; o Venesis não é um runtime próprio.

```text
venesis/
├── agents/          # Identidade e especificações de ZeroZero, Turing, Uncle, Rams, Ogilvy e Helena
├── core/            # Princípios e colaboração
├── skills/          # Skills do Turing (backend, frontend, data), orquestração, marketing (marketing, copywriting, social-media, conteudo), atendimento e fluxo criativo do Rams
├── integrations/    # Adaptadores por plataforma (Codex, OpenCode, Google Drive/MCP)
├── scripts/         # Instalador e geração de configurações
├── templates/       # Contexto de projeto e briefing criativo
├── AGENTS.md
├── CHANGELOG.md
└── README.md
```

## Instalação

Pré-requisitos: Git, Python 3.11+ e uma versão do Codex ou OpenCode compatível com agentes personalizados.

```bash
git clone https://github.com/vsantus/venesis.git
cd venesis
python scripts/install.py /caminho/do/projeto --target all --dry-run
python scripts/install.py /caminho/do/projeto --target all
```

No Windows, use `py -3` se necessário. O caminho do projeto deve existir.

| Plataforma | Target | Destino |
|---|---|---|
| [Codex](integrations/codex/README.md) | `codex` | `.codex/agents/*.toml` |
| [OpenCode](integrations/opencode/README.md) | `opencode` | `.opencode/agents/*.md` e `.opencode/skills/*/SKILL.md` |
| Ambas | `all` | Ambos os diretórios |

Instale somente os especialistas necessários:

```bash
python scripts/install.py /caminho/do/projeto --target opencode --agents turing rams
```

O instalador preserva arquivos existentes por padrão. Use `--force` apenas após revisar conflitos. Nenhum modelo, credencial, permissão ou configuração global é alterado. Reinicie a sessão do host e verifique a descoberta dos agentes e das skills.

## Exemplos de uso

```text
ZeroZero: transforme os apontamentos da revisão em um plano com prioridades e donos.
ZeroZero: o que falta para publicar a versão de homologação?
Ogilvy: monte o plano de campanha para o retiro, com público, oferta, verba e métricas.
Ogilvy: leia os resultados da campanha ativa e diga o que cortar.
Helena: monte comigo a base de conhecimento do negócio antes de responder cliente.
Helena: responda esta dúvida de cliente usando só informação aprovada e me mostre o rascunho.
Helena: o cliente achou caro; me ajude a tratar a objeção e registre o motivo.
Turing: implemente a tela de permissões do zero ao salvamento no banco.
Turing: revise o contrato da API e os casos de autorização.
Turing: avalie a migration e os riscos de integridade.
Uncle: revise o diff e execute os testes permitidos.
Rams: produza um carrossel de Instagram conforme o briefing da marca.
```

A sintaxe de invocação e a disponibilidade de ferramentas dependem do host. Berners e Codd não são mais agentes separados: viraram as skills `venesis-frontend` e `venesis-data` do Turing.

### Fluxo de desenvolvimento

O humano fala com ZeroZero, que enquadra o pedido, prioriza e define os critérios de aceite. Rams especifica a experiência, Turing implementa interface, serviços e dados (carregando as skills de cada camada), e Uncle revisa a qualidade. ZeroZero integra os resultados e reporta. O fluxo pode variar por tarefa e depende da capacidade de delegação do host.

### Fluxo criativo

Briefing → direção de arte → produção → revisão visual → aprovação → entrega para publicação. Rams pode produzir ativos com ferramentas disponíveis, sem publicar automaticamente. Consulte [a skill criativa](skills/rams-creative.md).

### Skills externas de design do Rams

Além das skills versionadas em `skills/`, o Rams usa estas skills externas para criar e revisar interfaces. Elas ficam isoladas no ambiente do agente e não são dependências automáticas do Venesis:

| Skill | Origem | Papel |
|---|---|---|
| `frontend-design` | [Anthropic Skills](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | Direção visual e implementação de interfaces com personalidade |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | Auditoria visual, acessibilidade e detecção de padrões genéricos |
| `taste-skill` | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | Avaliação de projetos prontos e recomendações criativas de design |

Para reproduzir o mesmo processo em outra máquina:

1. Instale as skills externas somente na pasta isolada do agente Rams.
2. Audite origem, licença, scripts, hooks e dependências antes de ativar uma skill.
3. Use `taste-skill` e `impeccable` para analisar o projeto existente antes de alterar telas.
4. Use `frontend-design` para criar a nova direção visual e entregar o handoff ao Turing.
5. Mantenha as skills internas do Venesis versionadas em `skills/`.

No projeto Despachante Jóia, esse fluxo gerou a prévia v14 e orientou a integração no Next.js. A instalação externa não adiciona credenciais, hooks globais, CLI ou binários nativos ao Venesis.

### Onde Rams salva os criativos

Por padrão, no **projeto consumidor**, em `creatives/instagram/AAAA/MM/campaign-slug/` (o canal varia conforme o briefing). O agente cria pastas sob demanda:

```text
campaign-slug/
├── briefing.md
├── drafts/       # Artes geradas, versionadas
├── sources/      # Fontes editáveis, quando disponíveis
├── approved/     # Cópias aprovadas explicitamente
├── caption.md
└── manifest.json
```

Para personalizar, copie [templates/venesis.config.json](templates/venesis.config.json) para a raiz do projeto consumidor como `venesis.config.json`. Sem configuração, os padrões acima se aplicam. A configuração é interpretada pelo Rams durante a execução; o instalador não cria pastas de artes nem fornece um motor de renderização. A produção depende das ferramentas e permissões do host.

**Teste:** solicite ao Rams um post para Instagram, com arte real salva em drafts/, fonte editável quando disponível, legenda e manifest. Peça os caminhos dos arquivos e revise antes de aprovar.

### Envio opcional para Google Drive

Há um servidor MCP local em [`integrations/google-drive/`](integrations/google-drive/README.md) que permite ao Rams sincronizar campanhas para o Drive, mantendo a cópia local como fonte da verdade. Usa OAuth 2.0 com escopo `drive.file`, credenciais e token fora do repositório e um modelo de configuração em [`templates/opencode.example.json`](templates/opencode.example.json). Nenhuma credencial ou ID de pasta é embutido no projeto.

Depois de autorizar e validar `drive_check_connection`, peça ao Rams: `sincronize a campanha instagram/AAAA/MM/slug com o Google Drive e informe os links`. A sincronização **não é aprovação**: o manifest permanece `draft`/`review` até aprovação humana; nada é excluído, sobrescrito, compartilhado automaticamente ou publicado.

Se já instalou o Rams, atualize o clone e regenere apenas esse agente (revise o arquivo local antes de usar --force):

```bash
git pull
python scripts/install.py /caminho/do/projeto --target all --agents rams --force
```

## Status e roadmap

Versão de desenvolvimento **0.3.0**. As configurações e o instalador existem; a compatibilidade em execução e os resultados dos agentes ainda precisam ser validados.

- [x] Generation 01 e especificações individuais
- [x] Generation 02: Turing full-stack com skills de backend, frontend e dados
- [x] Orquestração: ZeroZero como tech lead e product owner, com a skill `orchestration`
- [x] Marketing: Ogilvy com a skill `marketing` (plano, operação de anúncios e medição)
- [x] Atendimento: Helena com a skill `atendimento` (informação aprovada, objeções, encaminhamento e registro)
- [ ] Integração de leitura de plataformas de anúncios (depende de conta e sessão ou token autorizados)
- [x] Núcleo compartilhado e adaptadores Codex/OpenCode
- [x] Workflow criativo de Rams
- [x] Adaptador MCP local para Google Drive (foco inicial: OpenCode)
- [ ] Validação de execução do adaptador MCP em hosts reais
- [ ] Testes automatizados do instalador e smoke tests nos hosts
- [ ] Avaliações de comportamento em projetos reais
- [ ] Release estável e política de versionamento

## Contribuição e direitos

Sugestões e issues são bem-vindas. Preserve as especialidades fundadoras (Turing com as skills de backend, frontend e dados, Uncle e Rams), mantenha instruções independentes de stack e documente mudanças de comportamento. A licença de distribuição ainda será definida pelo mantenedor.

Os nomes são homenagens a referências históricas; o projeto não representa essas pessoas nem possui afiliação com elas ou com os fornecedores das plataformas.

---

<div align="center">

**VENESIS · Generation 02**  
Created by [vsantus](https://github.com/vsantus)

</div>
