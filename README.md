# claude-skills

Agent skills for Claude Code, Claude.ai, and other agent harnesses.

## Install

**Claude Code:**

```
/plugin marketplace add aleexwong/claude-skills
```

Then install individual plugins:

```
/plugin install design-taste@alex-skills
```

**Any agent (via [skills.sh](https://skills.sh) / `npx skills`):**

```
npx skills add aleexwong/claude-skills --skill design-taste
```

## Skills

| Plugin | What it does |
|---|---|
| [design-taste](plugins/design-taste) | Elicits your personal design taste through structured A/B rounds and produces a reusable taste doc. |
| [working-practices](plugins/working-practices) | Three engineering disciplines: verify before claiming, keep project memory, hold one source of truth. |
| [agent-legible](plugins/agent-legible) | Makes a site readable and callable by AI agents — Markdown mirrors, llms.txt, prerendered answers, MCP. |
| [browser-boundaries](plugins/browser-boundaries) | Three boundaries a browser app has to get right: what it spends on metered vendor APIs, what it can actually enforce, and what it keeps for a signed-out user. |
| [programmatic-seo](plugins/programmatic-seo) | Landing pages generated from one config list, plus the validation gates that keep a cluster from reading as thin duplicates. |
| [silent-webfonts](plugins/silent-webfonts) | Webfonts fail silently — request every face you use, and measure what actually loaded. |
| [mac-disk-cleanup](plugins/mac-disk-cleanup) | Finds what is using disk space on a Mac and safely deletes it, one approved item at a time. |

## See it run

**[aleexwong.github.io/claude-skills](https://aleexwong.github.io/claude-skills/)** — a full
session record: the taste doc it produced, plus all nine rendered A/B rounds embedded live.
Rounds 6–8 are interactive, so motion, disclosure and error states can actually be judged.

It's a worked example, not a template — a different session lands somewhere else, and should.
Source: [`docs/`](docs).

## License

MIT
