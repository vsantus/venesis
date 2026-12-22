import argparse
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = {
    "zerozero": "Orchestration, product ownership and delivery",
    "turing": "Full-stack engineering (frontend, backend and data)",
    "uncle": "QA and software quality",
    "rams": "UX/UI and creative direction",
    "ogilvy": "Marketing, campaigns and growth",
    "helena": "Customer service and consultative sales",
}
SKILLS = {
    "zerozero": ["orchestration"],
    "turing": ["venesis-backend", "venesis-frontend", "venesis-data"],
    "ogilvy": ["marketing", "copywriting", "social-media", "conteudo"],
    "helena": ["atendimento"],
}
SKILL_INFO = {
    "orchestration": (
        "Project orchestration for technical leadership and product ownership: scoping, prioritization, delegation, handoffs, verification and reporting to the human.",
        "antes de planejar uma entrega, quebrar um pedido em tarefas, delegar, acompanhar ou revisar trabalho.",
    ),
    "venesis-backend": (
        "Backend engineering for APIs, domain rules, authorization, integrations, async work, observability and service tests.",
        "antes de criar ou alterar endpoints, regras de negócio, permissões, integrações ou jobs.",
    ),
    "venesis-frontend": (
        "Frontend engineering for web interfaces, components, state, forms, WCAG 2.2 AA accessibility and performance.",
        "antes de criar ou alterar telas, componentes, estilos, estado, formulários ou acessibilidade.",
    ),
    "venesis-data": (
        "Data engineering for modeling, schema, migrations, indexes, transactions, integrity and queries.",
        "antes de criar ou alterar schema, migration, índice, consulta ou transação.",
    ),
    "marketing": (
        "Marketing operations for audience, offer, campaigns, ad platforms, metrics and reporting: what to measure, how to brief and when approval is required.",
        "antes de planejar campanha, analisar métrica, montar plano de mídia ou operar plataforma de anúncios.",
    ),
    "copywriting": (
        "Direct-response copywriting for ads, captions, emails, scripts, CTAs and landing pages: structure by format, persuasion with verifiable proof and review for invented claims.",
        "antes de escrever ou revisar headline, legenda, anúncio, e-mail, roteiro, CTA ou texto de página.",
    ),
    "social-media": (
        "Social media operations for editorial calendar, content pillars, formats per network, publishing with approval, community replies and engagement metrics.",
        "antes de montar calendário editorial, planejar publicação orgânica, responder comentários ou ler métricas de redes sociais.",
    ),
    "conteudo": (
        "Content production planning for video scripts, storyboards, carousels, articles, newsletters and podcasts: outline, creative brief, asset licensing and accessibility.",
        "antes de montar pauta, roteiro, storyboard ou briefing de produção de conteúdo.",
    ),
    "atendimento": (
        "Consultative customer service and sales for client conversations: approved-information base, conversation structure, tone, objection handling, escalation and conversation log. Use before answering a client, presenting the business, handling an objection or following up.",
        "antes de responder cliente, apresentar o negócio, tirar dúvida, tratar objeção ou fazer follow-up.",
    ),
}
INLINE = {"rams": ["skills/rams-creative.md"]}


def render_body(name, target):
    paths = ["core/principles.md", "core/collaboration.md", f"agents/{name}/identity.md", f"agents/{name}/instructions.md"]
    paths += INLINE.get(name, [])
    parts = [(ROOT / path).read_text(encoding="utf-8") for path in paths]
    skills = SKILLS.get(name, [])
    if skills:
        if target == "opencode":
            lines = ["# Skills", "Instaladas em `.opencode/skills/`. Carregue a skill relevante antes de mexer na área:"]
            lines += [f"- `{skill}`: {SKILL_INFO[skill][1]}" for skill in skills]
        else:
            lines = ["# Skills", "Este host não carrega skills sob demanda; o conteúdo completo de cada uma segue abaixo."]
            for skill in skills:
                lines += [f"## {skill}", (ROOT / f"skills/{skill}.md").read_text(encoding="utf-8").strip()]
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def render_agent(name, target):
    body = render_body(name, target)
    if target == "opencode":
        return f"---\ndescription: {AGENTS[name]}\nmode: subagent\n---\n\n{body}\n"
    payload = {"name": name, "description": AGENTS[name], "developer_instructions": body}
    text = "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in payload.items())
    assert tomllib.loads(text) == payload
    return text


def render_skill(skill):
    description = SKILL_INFO[skill][0]
    body = (ROOT / f"skills/{skill}.md").read_text(encoding="utf-8")
    return f"---\nname: {skill}\ndescription: {description}\n---\n\n{body}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    p.add_argument("--target", choices=["codex", "opencode", "all"], default="codex")
    p.add_argument("--agents", nargs="+", choices=list(AGENTS), default=list(AGENTS))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true")
    args = p.parse_args()
    project = args.project.resolve()
    if not project.is_dir():
        p.error("Project must exist")
    outputs = {}
    for target in (["codex", "opencode"] if args.target == "all" else [args.target]):
        folder = project / ("." + target) / "agents"
        if not folder.resolve().is_relative_to(project):
            p.error("Target outside project")
        for name in args.agents:
            path = folder / (name + (".toml" if target == "codex" else ".md"))
            outputs[path] = render_agent(name, target)
            if target == "opencode":
                for skill in SKILLS.get(name, []):
                    skill_path = project / ".opencode" / "skills" / skill / "SKILL.md"
                    outputs[skill_path] = render_skill(skill)
    for path in outputs:
        if path.is_symlink() or (path.exists() and not args.force):
            p.error(f"Refusing overwrite: {path}")
    for path, body in outputs.items():
        if not args.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
