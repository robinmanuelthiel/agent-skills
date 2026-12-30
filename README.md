# agent-skills

Portable [Agent Skills](https://agentskills.io/specification) by [robinmanuelthiel](https://github.com/robinmanuelthiel). The `skills/` directory is the single source of truth. The repository follows the layout the CLI discovers (`skills/<name>/SKILL.md`), so it also works with the [skills.sh](https://skills.sh) ecosystem.

| Skill | Purpose | Requirements |
| --- | --- | --- |
| [`app-design-rules`](skills/app-design-rules/SKILL.md) | Personal collection of design rules to design, build and review app UI (remove what is not needed, consistent components, clear icons, calm layout) and a default house style; learns from your design feedback | None; works best with four [companion skills](skills/app-design-rules/SKILL.md#companion-skills) |
| [`ci-optimization`](skills/ci-optimization/SKILL.md) | Audit and speed up CI/CD pipelines and cut their cost | None; the optional run-history collector needs Python 3.9+ and `gh` |
| [`setup-agent-environment`](skills/setup-agent-environment/SKILL.md) | Set up a cloud coding agent's environment to match local development: SDKs and tools, private registries (for example JFrog Artifactory) and Azure access via federated credentials, secrets, firewall, MCP servers, runners and verification (GitHub Copilot cloud agent, Actions mode) | Authenticated `gh` with repo admin access; Terraform and provider access (Azure, JFrog) for identities |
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

Requires Node.js 22.20 or newer.

```sh
# All skills, for every agent the CLI detects, user-wide
npx skills add robinmanuelthiel/agent-skills --skill '*' -g -y

# A single skill
npx skills add robinmanuelthiel/agent-skills --skill youtube-transcript-downloader -g

# Only for specific agents
npx skills add robinmanuelthiel/agent-skills --skill '*' -a claude-code -a codex -g -y
```

_Leave out `-g` to install into the current project instead. Update with `npx skills update -g`. Other methods (Claude plugin, Skillshare) are below._

Update later with `npx skills check -g` and `npx skills update -g`.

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

**Updates:** The plugin has no fixed `version`, so every new commit is an update. Turn on **Enable auto-update** for the marketplace in `/plugin` → **Marketplaces**, or update manually with `/plugin marketplace update robinmanuelthiel-skills`.

#### Claude Desktop

Plugins you add in the apps belong to your Claude account and work in chat (web, desktop, mobile) and Cowork. Plugins require a paid plan (Pro, Max, Ultra, Team or Enterprise). On Team and Enterprise, an Owner can restrict which marketplaces members may add.

1. Open **Customize** → **Plugins** → **Add** → **Add marketplace**.
2. Enter `robinmanuelthiel/agent-skills` and confirm.
3. Open the marketplace, choose `agent-skills` and **Install**.

**Updates:** Enable **Sync automatically** for the marketplace, or press **Check for updates**.

A plugin turned on for your account also appears in Claude as `agent-skills@synced`. Do not additionally install it with `claude plugin install` or Vercel Skills for that Claude Code, or the skill is registered twice. To keep an account-installed plugin out of Claude Code on one machine: `claude plugin disable agent-skills@synced`.

### Skillshare

```sh
skillshare install robinmanuelthiel/agent-skills --track -g
skillshare sync -g
```

Update with `skillshare check -g`, then `skillshare update --all -g` and `skillshare sync -g`. Skillshare owns the checkout, so make changes in a separate clone of this repository.
