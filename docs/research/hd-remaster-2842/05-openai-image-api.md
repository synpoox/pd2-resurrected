# OpenAI image API facts for the HD remaster batch (research, 2026-12-05)

All "seen" dates are 2026-12-05. V = verified from an official page fetched that day; U = unverified (memory, search snippet, or derived).

## Facts

| Fact | Value | Source | V/U |
|---|---|---|---|
| Newest models | `gpt-image-2.6-sunburst` (editing precision) and `gpt-image-2.6-flare` (fast), released 2026-11-04; 2.5 pair released 2026-09-08 | https://developers.openai.com/api/docs/changelog | V |
| 2.6 / 2.5 recommendation | "Choose Sunburst for workflows where editing precision matters most, Flare for fast everyday generation" | https://developers.openai.com/api/docs/guides/image-generation | V |
| gpt-image-2 | Deprecated; shutdown 2027-02-10; replacement 2.6 pair | https://developers.openai.com/api/docs/deprecations | V |
| gpt-image-1, 1-mini, 1.5, chatgpt-image-latest | Shut down (1: 2026-10-23; 1-mini, 1.5, chatgpt-image-latest: 2026-12-01). dall-e-2/3 removed 2026-05-12 | same | V |
| Endpoints, 2.6 models | `/v1/images/generations`, `/v1/images/edits` only. Model pages list Responses, Chat, Batch as NOT supported | https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst (and -flare) | V |
| Endpoints, 2.5 models and gpt-image-2 | generations, edits, and Batch | https://developers.openai.com/api/docs/models/gpt-image-2.5-sunburst | V |
| Responses API image tool | "gpt-5 and newer models should support the image generation tool" (the tool's image model list was not seen; 2.6 pages say Responses unsupported) | image-generation guide | V (partial) |
| Sizes | Presets 1024x1024, 1536x1024, 1024x1536. Custom WxH on Sunburst/Flare: multiples of 16, ratio 1:3 to 3:1, edge <= 3840, total pixels 655,360 to 8,294,400 (4K). Above 2560x1440 is experimental on 2.5 | image-generation guide | V |
| Quality (2.5/2.6) | low, medium, high, xhigh, max, auto (default auto) | image-generation guide | V |
| `complexity` (2.6) | low/medium/high, default high, no separate fee; higher can raise latency and "introduce unwanted changes" | same | V |
| `input_fidelity` | For gpt-image-2, omit it: "the model processes every image input at high fidelity automatically", so edit input tokens run high. Not stated for 2.5/2.6 | same | V (2.5/2.6: not stated) |
| Masks | Prompt-guided only: "may not follow its exact shape"; mask needs alpha channel, same format and size as image, under 50 MB; applies to the first image | same | V |
| Markup edits (2.5/2.6) | Transparent-PNG annotation layer matching the first image's size; no extra fee; do not combine with mask; max 16,777,216 px per layer | same | V |
| Reference images per request | Max count NOT stated in the pages I read (examples use 4). Keep the original as first input | same | U |
| Transparency | `background: transparent` with png or webp. Changelog: transparent background in preview for gpt-image-2 snapshots (2026-08-20) | same, changelog | V |
| Output formats | png (default), jpeg, webp; 2.6 adds svg (`n`=1) and animated gif | same | V |
| Seed / determinism | No seed parameter documented | same | V (absence in text read) |
| Streaming | `partial_images` 0-3; +100 output tokens per partial | same | V |
| Moderation | `moderation`: `auto` (default) or `low` | same | V |
| Org verification | "may need" API Organization Verification before GPT Image models | same | V |
| Known limits | Struggles with "precise placement in structured or layout-sensitive compositions", text, recurring-element consistency; complex prompts up to 2 min | same | V |
| Pixel registration | No feature guarantees pixel alignment. No upscaler or variations endpoint in the current docs | same | V (absence) / U |
| Rate limits (2.5 and gpt-image-2; 2.6 pages give none) | Build 250k TPM / 20 IPM; Launch 3M TPM / 150 IPM; Grow 8M TPM / 250 IPM | https://developers.openai.com/api/docs/models/gpt-image-2.5-sunburst | V |
| Tier thresholds | Build $5 paid, Launch $100, Grow $500 (monthly caps $500 / $5,000 / $200,000) | https://developers.openai.com/api/docs/guides/rate-limits | V |
| Latency | Up to ~2 min for complex prompts; typical per-image latency not published | image-generation guide | V (typical: U) |
| Batch API | `/v1/images/generations` and `/v1/images/edits` supported for 2.5 and gpt-image-2; 50% discount; 24h window (fixed); 50,000 requests and 200 MB per file; 2,000 batches/hour; queued-input-token limit per model (see Settings > Limits); batch does not use standard rate limits | https://developers.openai.com/api/docs/guides/batch | V |
| Batch for 2.6 | Model pages say unsupported; pricing page lists 2.6 batch rates anyway. Conflict, test one tiny batch | pricing + model page | U (conflict) |
| Flex / priority | No flex rows for image models; changelog 2026-11-17: new models will not support Flex | https://developers.openai.com/api/docs/pricing, changelog | V |
| Codex image gen metering | Counts against ChatGPT plan limits, "3-5x faster" drain than normal turns; credits after limit; not on Free; with API key, API pricing applies instead | https://learn.chatgpt.com/docs/pricing | V |
| Codex credit rates | GPT-Image-2 image: 200 in / 50 cached / 750 out credits per 1M tokens | same | V |
| ToS automation | Terms bar "automatically or programmatically extract data or Output" and circumventing rate limits. Applies to consumer ChatGPT. API use is under the Business Terms (not read) | https://openai.com/policies/terms-of-use/ | V (Business Terms: U) |
| Output ownership | "You own the Output"; OpenAI assigns its rights; similar outputs for others possible. Banned: using Output to train competing models | same | V |
| Free mod redistribution | No explicit statement. Ownership clause implies OK; consult Sharing and Publication Policy and Business Terms (not read) | same | U |
| Provenance | ChatGPT and API images (PNG/JPEG/WebP/GIF) carry C2PA and SynthID. Metadata lost on screenshot or conversion; SynthID survives most edits. Help page omits Codex and says API coverage excludes some deprecating models. Not required to keep | https://help.openai.com/en/articles/8912793 | V |

## Cost table

Rates are per 1M tokens, identical for gpt-image-2, 2.5 and 2.6 (https://developers.openai.com/api/docs/pricing, seen 2026-12-05):

| Item | Standard | Batch (50%) |
|---|---|---|
| Text input | $5.00 | $2.50 |
| Image input | $8.00 ($2.00 cached) | $4.00 ($1.00 cached) |
| Image output | $30.00 | $15.00 |

Per-image output token counts for 2.5/2.6 are NOT published in text (the cost calculator is interactive). Worked estimates below use the older-model table, which the guide still publishes (high: 4160 tokens at 1024x1024, 6208 at 1536x1024). This is U for 2.x, and `xhigh`/`max` will probably cost more. Input estimate: about 4,200 image tokens for one 1024x1024 reference at high fidelity (U, memory) plus about 300 text tokens.

| Request | Image in | Output | Sync total | Batch total |
|---|---|---|---|---|
| 1024x1024 ref, high -> 1024x1024 | 4,200 x $8/M = $0.034 | 4,160 x $30/M = $0.125 | ~$0.16 | ~$0.08 |
| 1024x1024 ref, high -> 1536x1024 | $0.034 | 6,208 x $30/M = $0.186 | ~$0.22 | ~$0.11 |

Scale: 3,000 sheets at 1024x1024 high is about $480 sync or $240 batch. Only the 2.5 models offer both batch and an edit-precision model (Sunburst).

## Local credential status (checked, no values printed)

- `OPENAI_API_KEY`: not set (process, User, Machine). `OPENAI_ORG_ID`: not set.
- `codex --version`: codex-cli 0.174.0.
- `~/.codex/auth.json`: `auth_mode` = `chatgpt` (ChatGPT subscription login; no API key field). `config.toml` model = gpt-6.2-sol.
- An API key and funded org (and possible org verification) are needed for the Images or Batch API.
