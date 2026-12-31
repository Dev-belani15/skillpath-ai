# SkillPath AI — a conversation that becomes a career roadmap

**V4 · multi-stream career discovery and personalized learning**

[**Live career guide on ChatGPT Sites**](https://skillpath-ai.roomyserval1024.chatgpt.site) · [Original math ML project (V1)](https://github.com/Dev-belani15/skillpath-ai/tree/v1-math)

The live deployment runs an equivalent JavaScript Worker port of the Python conversation and roadmap engines, with opt-in Groq access protected by server-side limits. This repository contains the FastAPI implementation.

The original trained Bayesian mathematics application is preserved on the [v1-math branch](https://github.com/Dev-belani15/skillpath-ai/tree/v1-math) and its [Embarko demo](https://skillpath-ai.embarko.app/) remains available. V4 is a cross-disciplinary contextual career guide; its career recommendations are not produced by the original trained mathematics model.

## Start

On Windows, extract the ZIP and run START_WINDOWS.bat (Python 3 installed); the initial dependency install uses the internet, but the default conversation does not.

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Open http://127.0.0.1:8000. FastAPI documentation: http://127.0.0.1:8000/docs.

## The experience

Explore 35 career domains, 128 specializations, 256 independently authored project choices and 384 structured learning milestones across science, medicine, engineering, mathematics, technology, commerce, finance, law and governance, arts, design, humanities, education, social science, languages, hospitality, trades and sport.
 
- Start with a free-text interest or browse the searchable career atlas.
- Broad school-stream choices (science, commerce, arts, PCM or PCB) lead to a clarifying question rather than a fixed recommendation.
- Distinct specializations have their own project, role, topics, learning deliverables and acceptance criteria.
- Choose a goal and weekly study time; revise answers and download a polished PDF including progress, source links and qualification notes.
- Regulated fields use safe educational exercises and describe the need to verify formal requirements with the relevant local authority; they do not give clinical, legal, financial or operational advice.

Example: an Agentic AI learner can explore workflow automation, tool-using assistants or multi-agent coordination. The workflow path asks about connecting steps and can lead to an inbox triage project; the multi-agent branch asks about handoffs and can lead to a research-and-review desk. Those are different contextual questions, not a single quiz with a renamed result.

Write an interest naturally, for example, “I like agentic AI.” SkillPath asks a relevant follow-up, distinguishes different specialties, and adjusts the next question according to each response. With an explicit correction, the conversation can change field. Your experience, goal, project choice and available weekly time inform the learning plan. You can revise earlier answers instead of accepting a fixed assessment.

The default system is a curated domain knowledge base and deterministic, context-sensitive dialogue engine. It does not use a trained career model, claim to infer aptitude, or promise employment. An unknown or ambiguous response is clarified rather than silently classified. The math-specific BKT of the original release is not applied to career fit.

Career suggestions are educational exploration, not an aptitude diagnosis or professional career counseling. Time estimates cover short practice plans, not degrees, admission, licensure or promises of job readiness. Requirements vary by jurisdiction. The project is independent of the organizations in the resource links.

## Optional AI interpretation

No API key is required for the built-in domains and pathways. If you choose to configure an optional Groq model, use server environment variables `SKILLPATH_GROQ_API_KEY` and `SKILLPATH_GROQ_MODEL`. Pick a model supporting chat completions and JSON output from the official provider documentation. Do not put a key in JavaScript, your repository, or public browser storage; configure it in a secure server environment. Users must opt in separately before sending a bounded, filtered vocabulary representation of their reply and the current question/options to the provider. Full conversation history is not sent. Optional AI can map a response to an existing suggestion or adapt the wording of the next grounded question to the learner's latest reply. Neither changes the validated career decision or invents a new career model; unrecognized input and provider failure never break the normal flow. The tested model is `openai/gpt-oss-120b`. External interpretation is optional, not a claim of unrestricted AI career counseling. An in-process global rate limit of five calls/minute and thirty/hour reduces anonymous paid-proxy abuse; production deployment would also need account-level quotas and edge rate limiting.

There is no user account or server-side conversation database in this prototype. Conversation and milestone state are stored in the local browser; users can clear it. The API processes bounded inputs without logging their content. Avoid including private details in replies.

## Architecture

- `knowledge.py` and `catalog_v4.json`: original domain and specialty knowledge, source references, project alternatives and milestone content.
- `dialogue.py`: pure contextual conversation state and branch selection; replay validated from user's responses.
- `roadmap.py`: prerequisite-ordered milestones, pacing, goals, project adaptation.
- `provider.py`: optional bounded external interpretation and follow-up generation, fail-closed.
- `main.py`: typed FastAPI endpoints, privacy and content-length guards.
- `web/`: responsive field discovery, conversational workspace, progress tracker and client-side PDF export.

## Deployment

The root FastAPI ASGI application and Python 3.12 configuration are compatible with Vercel’s Python runtime. Import this repository using the FastAPI framework preset and the repository root; no separate frontend build is required. The stateless API does not require a persistent database or an external AI key. Keep optional provider configuration disabled until a budget and appropriate rate limits have been set.

## Verification

```sh
pip install -r requirements-test.txt
python -m unittest discover -s tests -v
node --check web/app.js
```

The server defaults to local loopback and supports platform-assigned PORT for deployment. Do not overwrite live V1 before approving the new experience.
