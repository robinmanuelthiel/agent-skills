# agent-skills

Portable [Agent Skills](https://agentskills.io/specification) by [robinmanuelthiel](https://github.com/robinmanuelthiel). The `skills/` directory is the single source of truth. Every install method below reads the same files; nothing is generated or duplicated.

| Skill | Purpose | Requirements |
| --- | --- | --- |
| [`ci-optimization`](skills/ci-optimization/SKILL.md) | Audit and speed up CI/CD pipelines and cut their cost | None; the optional run-history collector needs Python 3.9+ and `gh` |
| [`youtube-transcript-downloader`](skills/youtube-transcript-downloader/SKILL.md) | Download YouTube subtitles/captions as clean text | `yt-dlp` and Python 3 (`brew install yt-dlp`) |

## Quick start

With the [Vercel Skills CLI](https://github.com/vercel-labs/skills) (needs Node.js; no GitHub login):

```sh
# All skills, for every agent the CLI detects, user-wide
npx skills add robinmanuelthiel/agent-skills --skill '*' -g -y

# A single skill
npx skills add robinmanuelthiel/agent-skills --skill youtube-transcript-downloader -g

# Only for specific agents
npx skills add robinmanuelthiel/agent-skills --skill '*' -a claude-code -a codex -g -y
```

Leave out `-g` to install into the current project instead. Update with `npx skills update -g`. Other methods (Claude plugin, Skillshare) are below.

## Install

Pick **one** method per agent. Installing the same skill through several managers on the same agent registers it twice.

| You use | Method |
| --- | --- |
| Claude Code, Codex, Copilot, OpenCode, Pi, Cursor and [other agents](https://github.com/vercel-labs/skills#supported-agents) | [Vercel Skills CLI](#vercel-skills-cli) |
| Claude Code only, with updates through Claude | [Claude plugin](#claude-plugin) |
| Claude Desktop, Claude on the web, Cowork | [Claude plugin in the app](#claude-desktop-web-and-cowork) |
| A [Skillshare](https://github.com/runkids/skillshare) setup | [Skillshare](#skillshare) |

### Vercel Skills CLI

Requires Node.js 22.20 or newer. No account or GitHub login is needed for public repositories.

```sh
# Show what is available without installing anything
npx skills add robinmanuelthiel/agent-skills --list

# Pick skills and agents interactively (project-local by default)
npx skills add robinmanuelthiel/agent-skills

# Install one skill for all your projects ("-g" = user-wide)
npx skills add robinmanuelthiel/agent-skills --skill youtube-transcript-downloader -g

# Install everything for specific agents without prompts
npx skills add robinmanuelthiel/agent-skills --skill '*' -a claude-code -a codex -g -y
```

Update later with `npx skills check -g` and `npx skills update -g`; remove with `npx skills remove youtube-transcript-downloader -g`. For project installs, drop `-g`.

The repository follows the layout the CLI discovers (`skills/<name>/SKILL.md`), so it also works with the [skills.sh](https://skills.sh) ecosystem. skills.sh has no registration step: a skill appears there once people install it with `npx skills add`.

### Claude plugin

This repository is also a Claude plugin marketplace (`.claude-plugin/marketplace.json`) with one plugin, `agent-skills`. Its skills are used as `/agent-skills:youtube-transcript-downloader`.

**Claude Code**

```text
/plugin marketplace add robinmanuelthiel/agent-skills
/plugin install agent-skills@robinmanuelthiel-skills
```

Equivalent shell commands:

```sh
claude plugin marketplace add robinmanuelthiel/agent-skills
claude plugin install agent-skills@robinmanuelthiel-skills
```

Or use the `/plugin` menu: **Marketplaces** → **Add marketplace** → `robinmanuelthiel/agent-skills`, then **Discover** → `agent-skills` → **Install**.

Updates: the plugin has no fixed `version`, so every new commit is an update. Turn on **Enable auto-update** for the marketplace in `/plugin` → **Marketplaces**, or update manually with `/plugin marketplace update robinmanuelthiel-skills`.

#### Claude Desktop, web and Cowork

Plugins you add in the apps belong to your Claude account and work in chat (web, desktop, mobile) and Cowork. Plugins require a paid plan (Pro, Max, Ultra, Team or Enterprise). On Team and Enterprise, an Owner can restrict which marketplaces members may add.

1. Open **Customize** → **Plugins** → **Add** → **Add marketplace**.
2. Enter `robinmanuelthiel/agent-skills` and confirm.
3. Open the marketplace, choose `agent-skills` and **Install**.

Updates: enable **Sync automatically** for the marketplace, or press **Check for updates**.

A plugin turned on for your account also appears in Claude Code (v2.1.273+) as `agent-skills@synced`. Do not additionally install it with `claude plugin install` or Vercel Skills for that Claude Code, or the skill is registered twice. To keep an account-installed plugin out of Claude Code on one machine: `claude plugin disable agent-skills@synced`.

For a one-off installation without a marketplace, zip the repository (`git archive --format=zip -o agent-skills.zip HEAD`) and use **Add** → **Upload plugin**.

#### Limits

- Skills load in chat, Cowork and Claude Code. This plugin has no hooks, agents or MCP servers, so there is nothing else to differ between clients.
- Anthropic's [feature matrix](https://claude.com/docs/plugins/platform-support) lists what each client loads if you extend the plugin.
- Marketplaces you add yourself in the apps are limited to GitHub and GitHub Enterprise repositories and public GitLab/Bitbucket repositories.

### Skillshare

```sh
skillshare install robinmanuelthiel/agent-skills --track -g
skillshare sync -g
```

Update with `skillshare check -g`, then `skillshare update --all -g` and `skillshare sync -g`. Skillshare owns the checkout, so make changes in a separate clone of this repository.

## Standards used

- [Agent Skills specification](https://agentskills.io/specification): `skills/<name>/SKILL.md` with `name` and `description`; CLI requirements are declared in `compatibility`.
- [Agent Plugins 1.0.0](https://agent-plugins.org/specification): root `plugin.json` for clients that load portable plugins. It discovers `skills/` without copies.
- [Claude plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces): `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`, both pointing at the same `skills/` directory.

## Add or change a skill

```sh
gh repo clone robinmanuelthiel/agent-skills && cd agent-skills
mkdir skills/my-skill
```

Create `skills/my-skill/SKILL.md`:

```yaml
---
name: my-skill
description: What it does and when the agent should use it.
compatibility: Requires <the actual CLI>. Omit when there are no requirements.
---
```

Use lowercase hyphenated directory names that match `name`, relative paths and no machine-specific data. Then validate, review and publish:

```sh
uvx --from 'git+https://github.com/agentskills/agentskills.git#subdirectory=skills-ref' skills-ref validate skills/my-skill
claude plugin validate .
npx skills add . --list
gitleaks detect --no-banner
git add skills/my-skill && git commit -m "Add my-skill" && git push
```

Do not publish credentials, personal identifiers or private workflows here. Keep those in a private skills repository.

## License

[MIT](LICENSE). `youtube-transcript-downloader` is adapted from [`michalparkola/tapestry-skills`](https://github.com/michalparkola/tapestry-skills) (MIT, © 2025 Tapestry Skills Contributors). Third-party dependencies are not vendored.
