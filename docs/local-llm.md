# Optional local tutor

SkillPath needs no external API key. The adaptive engine, hints, grading and worked answers run without a language model. Hints are always authored and never disclose the solution through a model. After submitting an answer, a learner may ask for a short explanation. If Ollama is enabled, its note appears beneath the original worked answer. Generated notes can be wrong; they never change a grade or a mastery estimate.

**To enable on your computer:** install [Ollama](https://ollama.com/download), start its local service, and explicitly download a model, for example `ollama pull qwen2.5:1.5b`. The download needs an internet connection; SkillPath itself never downloads models. Start SkillPath with these server environment variables:

| Variable | Value |
| --- | --- |
| `SKILLPATH_LOCAL_LLM` | `1` to opt in; unset by default |
| `SKILLPATH_OLLAMA_MODEL` | Name of an already installed local model, default `qwen2.5:1.5b` |
| `SKILLPATH_OLLAMA_URL` | Default `http://127.0.0.1:11434`; alternatively `http://ollama:11434` on a trusted private container network |

Set `OLLAMA_NO_CLOUD=1` **on the Ollama service itself** and restart it, as described in [Ollama’s local-only FAQ](https://docs.ollama.com/faq#how-do-i-disable-ollamas-cloud-features). Select an actual downloaded model, not a cloud-routed alias. SkillPath also rejects names containing `cloud`. For local-only use, keep Ollama bound to loopback or a private container network; do not publish its port to the internet. An app hosted elsewhere cannot reach an Ollama service on your own laptop via loopback. Local inference still needs RAM and CPU. If a first response is slow, warm up the model locally with `ollama run qwen2.5:1.5b "Say ready."` and try the exercise again.

The server sends only the exercise, its vetted worked answer and the optional capped follow-up text to the configured local service; it does not send account data or progress. No remote hosts, redirects, external proxy, tools or arbitrary model selection. Clients receive plain text, not executable content. A disabled, busy, missing or unresponsive model falls back to the authored answer labeled `curated`; actual generated notes are labeled `local_llm`. Two generations at a time are allowed per process; the client uses an 8-second socket timeout. `/api/health` reports tutor configuration and the last observed availability for up to one minute. A null availability means untested/stale, not ready. No hosted paid or Groq service is used.
