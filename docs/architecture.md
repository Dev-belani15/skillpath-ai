# Architecture & engineering decisions

## Request lifecycle

1. POST `/api/session` issues an opaque session cookie and pseudonymous learner ID; the server stores a credential digest instead of the raw session token.
2. GET `/api/dashboard` returns skill estimates and an adaptive recommendation. A recommendation uses model-estimated mastery, minimum evidence, skill prerequisites and review recency. The policy is transparent rules on model output, not a separately trained recommender.
3. GET `/api/next` selects a suitable non-recent question and issues a lesson-bound attempt identifier. The answer key stays on the backend.
4. POST `/api/answer` grades the selected choice, updates the skill estimate using fitted BKT parameters and records the attempt atomically. Duplicate submissions of the same answer replay the result without recording it twice.
5. POST `/api/tutor` serves an authored hint before an attempt, or a worked explanation afterward. The optional local-model supplement cannot affect grading or mastery; its failure falls back to the authored explanation.
6. DELETE `/api/session` erases the current learner and their dependent records and clears the cookie. Data is never shared across learner sessions.

## Model

BKT models a latent learned/not-learned state with initial, guess, slip and learn parameters. Each response supplies evidence; afterward the model allows a transition from unlearned to learned. This is a probabilistic estimate, distinct from predicted next-answer correctness. A simple constant-rate baseline and a learner-separated holdout assess predictive quality. See the model card for training methodology and limitations.

## Deployment boundary

Training and the optional LLM are intentionally not on the normal request/deployment path. SQLite WAL and explicit write transactions provide a compact, single-node runtime. To scale across multiple instances, migrate storage to PostgreSQL, add a structured background training/job service (e.g. Redis-backed workers), implement versioned migrations and observability, and keep model artifact promotion separate from request processing. These are proposed production extensions, not implemented features.

## Data handling

Use only pseudonymous demo sessions, minimal retention and server-side answer keys. Raw ASSISTments records remain outside the source package. The application does not claim that an inferred mastery probability is an individual's grade or educational diagnosis. For public-facing learner use, add access controls and policies appropriate to the intended setting and age group before collecting real student data.
