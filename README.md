# humans.mcp

A local MCP server that gives a product team, and the models working beside it, a shared set of starting assumptions about customers. It also tests decisions and roadmap items against them.

## Why it works this way

Personas describe who a team imagines. Scoring methods such as RICE rank what a team already believes. humans.mcp treats every claim about customers as a prior with a stated strength, a limit and a source, which your own evidence can then outrank. The layers cascade, rather like styles in a stylesheet.

| Layer | Question it answers | Basis |
| --- | --- | --- |
| Individual | How does one person tend to decide? | Judgement and decision research |
| Motivation | What keeps a person engaged willingly? | Self-determination theory |
| Strategic | What happens when others act on their own interests? | Game theory and its experiments |
| Population | Who are your customers likely to be? | UK official statistics |
| Context | What circumstances change the picture? | Behavioural, social and financial |
| Project | What have you learned yourselves? | `humans.project.json` |

Three less common choices shape the test:

1. **Protective checks cannot be traded away.** If a decision harms one, the outcome is `stop`, whatever its reach or revenue.
2. **Ignorance is scored.** A protective check backed only by assumption returns `find_out_first`, with the cheapest research to do.
3. **Rankings report their own fragility.** The roadmap tool re-draws weakly evidenced answers 2,000 times and shows how often each item keeps its place.

## Add it to a project

Install [uv](https://docs.astral.sh/uv/), copy `humans_mcp.py` into the project (for example `tools/`), then add this to `.mcp.json` at the project root:

```json
{
  "mcpServers": {
    "humans": {
      "command": "uv",
      "args": ["run", "tools/humans_mcp.py"],
      "env": { "HUMANS_PROJECT_FILE": "humans.project.json" }
    }
  }
}
```

The configuration key is `humans` because some clients reject dots in server names; the server still identifies itself as `humans.mcp`. In Claude Desktop, put the same block in `claude_desktop_config.json` and use absolute paths for both files. Without uv, run `pip install "mcp>=2,<3"` and use `python` as the command.

To make the test routine, add this to `CLAUDE.md` or your agent instructions:

> Before proposing a feature, call `humans_get_starting_point`. Before recommending a decision or ranking a roadmap, run the humans.mcp test. Mark anything you cannot evidence as unknown.

## Tools

| Tool | Use |
| --- | --- |
| `humans_get_starting_point` | The layered defaults for a population and context |
| `humans_get_test` | The checks to answer |
| `humans_test_decision` | One decision, one outcome, next research |
| `humans_prioritise_roadmap` | Ranked items, blocked items and stability |
| `humans_record_evidence` | Add your research so it outranks a default |

Populations are `uk` and `global`. Contexts are `first_use`, `habitual`, `time_pressured`, `public`, `shared`, `network`, `low_resilience`, `credit`, `savings` and `subscription`.

## Reading a result

Outcomes are applied in this order.

| Outcome | Meaning |
| --- | --- |
| `stop` | A protective check is harmed |
| `find_out_first` | A protective check is unknown or assumed |
| `rethink` | Overall fit is below zero |
| `test_first` | Under half of the weighted checks have evidence |
| `proceed_with_conditions` | Some harms need an owner and a measure |
| `proceed` | No known conflict |

Fit runs from -1 to 1. Each answer (+1, 0 or -1) is multiplied by the strength of the principle (strong 1.0, moderate 0.7, contested 0.4, theoretical 0.25) and the quality of evidence (observed 1.0, research 0.7, assumption 0.4). Roadmap priority is `reach × value × (1 + fit) / 2 ÷ effort`.

These weights are design judgements. No study validates them, and the test itself has not yet been validated against product outcomes. Treat it as a structured challenge to a decision.

## The evidence, and how far to trust it

**Individual.** A meta-analysis of 58 studies found a sizeable average default effect with wide variation ([Jachimowicz and others, 2019](https://ideas.repec.org/a/cup/bpubpo/v3y2019i02p159-186_00.html)). Nudging in general is disputed once publication bias is corrected ([Maier and others, 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9351501/)). Changing what people intend moves what they do by a smaller amount ([Webb and Sheeran, 2006](https://pubmed.ncbi.nlm.nih.gov/16536643/)). Loss aversion has a large supporting literature ([Brown and others, 2024](https://www.aeaweb.org/doi/10.1257/jel.20221698)) and a serious challenge ([Gal and Rucker, 2018](https://papers.ssrn.com/abstract=3049660)), so it is weighted as contested. Choice overload averaged close to nothing ([Scheibehenne and others, 2010](https://edoc.unibas.ch/48789)).

"Individual psychology" is read here as the psychology of one person. Adler's school of the same name appears as a single `belonging` check, marked theoretical.

**Motivation.** Autonomy, competence and relatedness are well supported across meta-analyses ([Ryan and others, 2022](https://selfdeterminationtheory.org/wp-content/uploads/2023/01/2023_RyanDuineveldDiDomenicoEtAl_Meta.pdf); [Slemp and others, 2024](https://selfdeterminationtheory.org/wp-content/uploads/2024/02/2024_SlempFieldRyanEtAl_Interpersonal.pdf)). Much of it comes from schools, workplaces and health, so applying it to products is an inference.

**Strategic.** Laboratory evidence shows that many people cooperate conditionally ([Thöni and Volk, 2018](https://econpapers.repec.org/RePEc:eee:ecolet:v:171:y:2018:i:c:p:37-40)), reject some unequal offers ([Oosterbeek and others, 2004](https://econwpa.ub.uni-muenchen.de/econ-wp/exp/papers/0401/0401003.pdf)) and extend trust in measurable ways ([Johnson and Mislin, 2011](https://econpapers.repec.org/RePEc:eee:joepsy:v:32:y:2011:i:5:p:865-889)). The `incentives` and `repeated-game` checks are modelling disciplines.

**Population.** 18% of adults in England scored at Level 1 or below in literacy ([OECD, 2023 survey](https://www.oecd.org/en/publications/survey-of-adults-skills-2023-country-notes_ab4f6b8c-en/united-kingdom_02bc78e4-en.html)). About one in four people in the UK are disabled, and 46% of families had under £1,500 in savings ([DWP, 2024 to 2025](https://www.gov.uk/government/statistics/family-resources-survey-financial-year-2024-to-2025/family-resources-survey-financial-year-2024-to-2025)). In May 2024, 49% of UK adults showed a characteristic of vulnerability and 24% had low financial resilience ([FCA, financial inclusion](https://www.fca.org.uk/publication/financial-lives/fls-2024-financial-inclusion.pdf); [FCA, key findings](https://www.fca.org.uk/publication/financial-lives/financial-lives-survey-2024-key-findings.pdf)).

**Context.** The financial checks for credit and savings draw on the [Consumer Duty](https://handbook.fca.org.uk/handbook/PRIN/2A/2.html). Most behavioural and social context checks are practice heuristics and carry the lowest weight.

**Beyond the UK.** Much research samples an unusual slice of humanity ([Henrich and others, 2010](https://pubmed.ncbi.nlm.nih.gov/20550733/)). The `global` setting therefore drops the UK figures and asks you to check locally. It does not yet include country packs, so consider accessibility and literacy yourself.

## Limits

- The server cannot verify a note. A dishonest or over-eager answer will pass, so review notes and the `set_aside` list before relying on a result.
- A model answering the checks may invent observations. Ask it for the source behind every `observed`.
- Evidence recorded as `contradicts` removes an ordinary default for your project. Protective checks stay active.
- Statistics age. Check the population figures at least once a year.
- Keep personal data out of notes and `humans.project.json`.
- A passing result is no substitute for legal, accessibility or Consumer Duty review.

## Further reading

- Deci and Ryan's framework through its own [research library](https://selfdeterminationtheory.org/)
- [Model Context Protocol documentation](https://modelcontextprotocol.io/)
- [FCA Financial Lives survey](https://www.fca.org.uk/publications/financial-lives/financial-lives-survey-2022-key-findings), 2022 edition, for trend comparison

## Host it for anyone

Run `python humans_mcp.py --http` to serve the tools over streamable HTTP at `/mcp`. It reads the `PORT` variable and defaults to 8000.

Web mode differs from local use:

- `humans_record_evidence` is removed and no project file is read, so one visitor cannot change another's results.
- Roadmaps are limited to 20 items and requests to 256 KB.
- There is no sign-in and no rate limit. Anyone with the address can call it.

### Deploy on Render

1. Put `humans_mcp.py`, `Dockerfile` and this guide in a GitHub repository.
2. In [Render](https://render.com/docs/your-first-deploy), create a web service from that repository using the Docker runtime.
3. Choose an instance type. Free services sleep after 15 minutes without traffic and can take about a minute to wake.
4. Your address is the service URL followed by `/mcp`.

### Connect to it

In Claude Code: `claude mcp add --transport http humans https://YOUR-SERVICE.onrender.com/mcp`

In Claude on the web or desktop, add the same address as a custom connector.

### Tell people what happens to their input

Decisions and notes are sent to your server. Ask users to leave out personal and confidential information, and check what your host logs.
