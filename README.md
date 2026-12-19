# swiss-shab-signals

<!-- mcp-name: io.github.devlollc/swiss-shab-signals -->
mcp-name: io.github.devlollc/swiss-shab-signals

Swiss company **trigger events** from the public **SHAB** (Schweizerisches Handelsamtsblatt, the Swiss Official Gazette of Commerce): newly registered, changed and deleted companies by canton and date. A Python client and a stdio [MCP](https://modelcontextprotocol.io) server. No API key, no login, standard library only.

A new company, a change of the register entry or a liquidation is the moment a B2B team wants to know about. The source is the federal Amtsblattportal API (`amtsblattportal.ch/api/v1/publications`), rubric HR (commercial register).

```
pip install swiss-shab-signals
```

```python
from swiss_shab_signals import ShabClient

c = ShabClient()
for s in c.signals("new", canton="ZG", date_from="2026-12-01", max_results=10):
    print(s.date, s.company, s.town, s.url)

print(c.summary("2026-12-01", "2026-12-07"))   # counts only, no names
```

`kind` is `new` (HR01, Neueintragung), `changed` (HR02, Mutation) or `deleted` (HR03, Löschung).

## MCP server

```json
{"mcpServers": {"swiss-shab-signals": {"command": "uvx", "args": ["swiss-shab-signals"]}}}
```

Two read-only tools:

- `list_swiss_company_signals(kind, canton, date_from, date_to, max_results)`: legal-entity events with company name, town, canton, date and a link to the SHAB publication.
- `swiss_signal_counts(date_from, date_to, by_canton)`: aggregate counts per kind (and canton), no company names.

### Try it on Glama

[![swiss-shab-signals MCP server](https://glama.ai/mcp/servers/devlollc/swiss-shab-signals/badges/score.svg)](https://glama.ai/mcp/servers/devlollc/swiss-shab-signals)

The server has a listing on [Glama](https://glama.ai/mcp/servers/devlollc/swiss-shab-signals), where you can browse its tools, check its quality score and test it online with [MCP Inspector](https://glama.ai/mcp/inspector) before installing it.

## What it returns, and what it does not

- **Legal entities only.** A publication is kept when the title carries the legal form of a juridical person: AG, SA, GmbH, Sàrl, Sagl, cooperative (Genossenschaft, société coopérative), foundation (Stiftung, Fondation, Fondazione). Sole proprietorships, partnerships (Kollektiv-, Kommanditgesellschaft, SNC, SCS) and anything else are dropped, because their titles carry a natural person's name. Tests cover German, French and Italian titles.
- **Titles only.** The package never fetches a publication body, where board members and other persons are listed.
- Counts in `swiss_signal_counts` include every publication of the period, sole proprietorships too, and hold no names.
- Be gentle: the portal is a public federal service. Keep calls sparse and cache results. This is an unofficial client; the data and its terms belong to the Swiss Confederation (shab.ch).
- A weekly CI job calls the live API and fails if its shape changes.

## Why it exists

Built and maintained by [devlo](https://devlo.ch), a Swiss B2B outbound prospecting agency. Trigger events decide who we contact and when, and this is the public-data part of that, extracted so anyone can use it. See also [swiss-uid-register](https://github.com/devlollc/swiss-uid-register) for UID (CHE) lookups.

MIT licence.
