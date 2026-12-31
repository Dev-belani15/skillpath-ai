"""Original SkillPath exploration exercises. Hours are rough practice budgets, not job-readiness estimates."""
def _items(text):
    return [item.strip() for item in text.split("|") if item.strip()]

def _track(title, aliases, description, skills, milestones, projects, source):
    return dict(title=title, aliases=_items(aliases), description=description, skills=_items(skills),
                milestones=[dict(title=t, topics=_items(s), deliverable=d, hours=h) for t,s,d,h in milestones],
                projects=[dict(id=i,title=t,aliases=_items(a),brief=b) for i,t,a,b in projects], source=source)

def _domain(title, aliases, overview, tracks):
    return dict(title=title, aliases=_items(aliases), overview=overview, tracks=tracks)

DOMAINS = {}
DOMAINS["agentic-ai"] = _domain("Agentic AI", "agentic ai|ai agents|agentic systems|autonomous agents|agent engineering|ai agent|agentic",
    "Build software that chooses actions, calls bounded tools, or hands work to another role. Decide where a simple rule is better than a model.", {
    "workflow-automation": _track(
        "Workflow automation",
        "workflow automation|automating workflows|automate repetitive tasks|automation|workflow agents|no code|n8n|automate tasks",
        "Turn one repetitive process into a dependable sequence, with a person approving anything that changes the outside world.",
        "Workflow mapping|State machines|Idempotency|Recovery",
        [
            ["Map one repeatable task","Triggers|States|Human decisions","Draw the happy path and two failure paths for one recurring task.",3],
            ["Build a resumable workflow","JSON inputs|Validation|Checkpoints","Accept a sample event, pause for review, then resume from the saved step.",6],
            ["Prove retries are safe","Duplicate events|Time budgets|Audit history","Replay a duplicate and a timeout; record why neither created a second action.",4],
        ], [
            ["inbox-triage","Inbox triage desk","support tickets|inbox|ticket triage|email","Route fictional requests to a queue, draft a response, and wait for approval; never send a real email."],
            ["intake-router","Intake to checklist","intake|form|onboarding|checklist","Convert sample intake forms into task checklists; flag missing information and resume after review."],
        ], "https://docs.langchain.com/oss/python/langgraph/workflows-agents"),
    "tool-using-agents": _track(
        "Tool-using assistants",
        "tool using agents|tool calling|tool use|function calling|tools|function calls|assistants|mcp",
        "Teach an assistant when to consult a small tool, validate its arguments, and explain an answer using the result.",
        "Tool schemas|Argument validation|Tool routing|Evaluation",
        [
            ["Write one tool contract","Inputs and outputs|Error states|Fixtures","Implement a local catalog lookup with typed inputs and a predictable not-found response.",4],
            ["Choose tools deliberately","Read-only tools|Clarifying questions|Grounded answers","Route a request to a lookup, a calculator, or a clarifying question and show what was actually used.",6],
            ["Test uncertain inputs","Golden cases|Unknown IDs|Tool failures","Demonstrate a successful lookup, an ambiguous request, and a failed tool call without inventing results.",4],
        ], [
            ["catalog-concierge","Catalog concierge","catalog|inventory|shopping assistant","Answer questions about a fictional inventory using lookup and comparison tools; quote the relevant record."],
            ["study-library","Study library assistant","library|study assistant|reading","Find a lesson and estimate reading time from a local collection; ask when the lesson name is ambiguous."],
        ], "https://openai.github.io/openai-agents-python/"),
    "multi-agent-coordination": _track(
        "Multi-agent coordination",
        "multi agent|multi-agent systems|agent teams|multiple agents|agent handoff|orchestration|agents working together",
        "Split work only where specialized roles actually help. Compare a handoff against a single-worker baseline.",
        "Role boundaries|Structured handoffs|Disagreement handling|Tracing",
        [
            ["Define the handoff","Role responsibilities|Shared artifacts|Stop conditions","Write a handoff record with the exact evidence the next role needs.",4],
            ["Coordinate two bounded roles","Reviewer feedback|Routing|Iteration limits","Build a planner and reviewer that can disagree, revise once, and stop.",6],
            ["Compare with one worker","Blind review|Failure traces|Cost budget","Run the same five tasks with one and two workers. Show one case where the handoff helped or hurt.",5],
        ], [
            ["research-desk","Research and review desk","research team|research desk|writer reviewer|fact check","One role drafts from a supplied reading packet; another flags unsupported claims and returns cited revisions."],
            ["release-panel","Release readiness panel","release|review panel|qa team","A planner proposes a release checklist from a mock brief; a checker spots missing acceptance criteria."],
        ], "https://openai.github.io/openai-agents-python/multi_agent/"),
})

DOMAINS["llm-rag"] = _domain("Language models & retrieval", "llm|rag|large language models|language models|retrieval augmented generation|generative ai|chatbot",
    "Build assistants whose sources and limitations people can inspect.", {
    "retrieval": _track(
        "Document retrieval",
        "document search|retrieval|semantic search|embeddings|knowledge base",
        "Make a reading collection searchable and show exactly which passage supports each answer.",
        "Chunking|Retrieval|Citations",
        [
            ["Build a tiny corpus","Document IDs|Chunk boundaries","Index ten original notes and keep links back to each paragraph.",3],
            ["Retrieve with evidence","Keyword baseline|Ranking|Citation links","Show the top passages for five real questions and inspect bad matches.",5],
            ["Handle absent answers","Abstention|Reference questions","Publish an evaluation set containing both answerable and unanswerable questions.",4],
        ], [
            ["handbook-finder","Handbook finder","handbook|faq","Build a search page that returns exact handbook passages and says when a policy is missing."],
            ["notes-map","Reading notes map","notes|research notes","Connect questions to excerpts from a personal reading pack and let readers inspect the originals."],
        ], "https://sbert.net/"),
    "llm-evaluation": _track(
        "Model evaluation",
        "evals|model evaluation|testing llms|prompt evaluation|benchmark",
        "Judge language-model outputs against clear criteria rather than choosing the most convincing wording.",
        "Rubrics|Test sets|Error analysis",
        [
            ["Define useful output","Acceptance criteria|Failure labels","Write a rubric and label a small batch of sample summaries.",3],
            ["Build a comparison harness","Paired examples|Blind evaluation","Compare two versions on identical inputs with author names hidden.",5],
            ["Explain tradeoffs","Disagreement|Regression cases","Show which examples improved and which got worse, not just a single score.",4],
        ], [
            ["summary-review","Summary review bench","summaries|review bench","Compare short summaries against source material and highlight omitted or unsupported facts."],
            ["reply-lab","Reply regression lab","reply|support bot","Create fixtures for polite, accurate responses to fictional help requests and catch changed behavior."],
        ], "https://huggingface.co/docs/evaluate/"),
})

DOMAINS["applied-ml"] = _domain("Applied machine learning", "machine learning|applied ml|predictive modeling|data science|ml engineer|training models",
    "Turn examples into predictions and compare them with a simple baseline.", {
    "forecasting": _track(
        "Forecasting",
        "forecasting|time series|demand|prediction",
        "Predict a future quantity without letting future information leak into training.",
        "Time splits|Seasonal baseline|Backtesting",
        [
            ["Make a baseline","Date indexes|Seasonal patterns","Plot demand and predict the next period using a repeat-last-week rule.",3],
            ["Backtest in time order","Rolling validation|Features","Compare a small trained model to the baseline over several past cutoffs.",6],
            ["Explain misses","Errors by period|Uncertainty","Show three bad forecasts and describe when the system should defer.",4],
        ], [
            ["bike-demand","Bike demand planner","bikes|bike sharing","Forecast daily bike rentals and compare with last week's value."],
            ["bakery-plan","Bakery prep planner","bakery|food waste","Use synthetic daily sales to suggest preparation ranges, noting holidays as exceptions."],
        ], "https://scikit-learn.org/stable/"),
    "classification": _track(
        "Classification",
        "classification|labels|classify|text classifier|categorization",
        "Sort examples into useful categories and review uncertain predictions before taking action.",
        "Label design|Data splits|Confusion matrix",
        [
            ["Define labels","Ambiguity|Baselines","Write label guidelines and create a majority-class baseline.",3],
            ["Train and compare","Held-out data|Pipelines","Fit a small classifier and inspect the confusing pairs on the holdout.",5],
            ["Design human review","Thresholds|Mistake analysis","Route uncertain examples to a review queue and show sample mistakes.",4],
        ], [
            ["ticket-labeler","Ticket labeler","tickets|support categorization","Label synthetic support messages and route ambiguous requests for review."],
            ["recipe-tags","Recipe tagger","recipe|food","Classify short recipe descriptions into meal categories; show the uncertain cases."],
        ], "https://scikit-learn.org/stable/"),
})

DOMAINS["data"] = _domain("Data engineering & analytics", "data|data engineering|analytics|data analyst|sql|data pipelines",
    "Make raw records dependable and turn them into answers that another person can reproduce.", {
    "data-engineering": _track(
        "Data pipelines",
        "etl|elt|data pipelines|warehousing|ingestion",
        "Move records from a messy input into reliable tables without losing their history.",
        "SQL|Validation|Incremental loads",
        [
            ["Inspect the source","Records|Schemas","Describe the source format and isolate invalid rows with a reason.",3],
            ["Build a repeatable load","Incremental imports|Deduplication","Import two batches and prove that replaying one leaves counts unchanged.",6],
            ["Recover from a bad delivery","Quarantine|Replay","Repair an invalid batch and explain how consumers can detect stale data.",4],
        ], [
            ["transit-feed","Transit feed loader","transit|bus|transport","Load mock station updates, handle late arrivals, and publish a clean departures table."],
            ["orders-warehouse","Orders warehouse","orders|sales data","Normalize sample order exports and separate edits from new purchases."],
        ], "https://duckdb.org/docs/stable/"),
    "analytics": _track(
        "Decision analytics",
        "dashboard|business intelligence|analysis|reporting",
        "Answer a concrete business question and make the assumptions visible.",
        "SQL|Metric definitions|Visualization",
        [
            ["Define a decision","Metric grain|Stakeholder question","Write one question that would change a team's decision and name its denominator.",3],
            ["Reconcile the numbers","Joins|Null values","Produce a query and reconcile its totals against the source.",5],
            ["Tell the decision story","Charts|Caveats","Deliver a chart with an actionable interpretation and one limitation.",4],
        ], [
            ["stockout-monitor","Stockout monitor","stockout|retail inventory","Compare days out of stock across mock stores without confusing missing reports for zero stock."],
            ["events-funnel","Attendance funnel","events|attendance","Show where registrations drop before attendance and distinguish cancellations from no-shows."],
        ], "https://www.postgresql.org/docs/current/tutorial.html"),
})

DOMAINS["backend"] = _domain("Backend engineering", "backend|back end|backend development|server side|apis|software engineering",
    "Build the services that protect data, enforce rules, and keep working when requests fail.", {
    "api-engineering": _track(
        "API engineering",
        "rest api|apis|fastapi|web services|server endpoints",
        "Design endpoints that stay predictable when callers retry or provide incomplete data.",
        "HTTP contracts|Validation|Transactions",
        [
            ["Model the resource","Identifiers|State transitions","Define three allowed operations and the errors a client can recover from.",3],
            ["Build the API","Persistence|Status codes","Implement the operations with validation and a local database.",6],
            ["Prove its behavior","Duplicate requests|Integration testing","Add tests for conflicting edits, invalid inputs, and repeated submissions.",4],
        ], [
            ["booking-api","Workshop booking API","booking|reservations","Accept reservations up to a fixed capacity and demonstrate that two users cannot claim the last seat."],
            ["library-loans","Library loans API","loans|library api","Manage checkouts and returns with consistent due dates and clear duplicate handling."],
        ], "https://fastapi.tiangolo.com/"),
    "distributed-jobs": _track(
        "Reliable background jobs",
        "message queues|workers|distributed systems|job queues|event driven",
        "Move slow work off the request path and make failures observable and recoverable.",
        "Queues|Idempotency|Retries",
        [
            ["Design a job lifecycle","Queue states|Job identifiers","Draw how queued, running, failed, and finished jobs are recorded.",3],
            ["Build a worker","Retries|Timeouts","Process local jobs and persist enough state to resume after a restart.",6],
            ["Test delivery twice","Deduplication|Visibility","Demonstrate what happens if a worker stops just after finishing its work.",5],
        ], [
            ["exports-queue","Report export queue","reports|exports","Generate fictional reports in a worker and expose job status and a retry action."],
            ["thumbnail-worker","Thumbnail workshop","images|thumbnail","Resize sample images once per requested size, even when a job is replayed."],
        ], "https://docs.celeryq.dev/en/stable/"),
})

DOMAINS["cybersecurity"] = _domain("Defensive cybersecurity", "cybersecurity|cyber security|security|blue team|defensive security|infosec",
    "Protect systems you administer using permission boundaries, trustworthy records, and clear response plans.", {
    "detection": _track(
        "Security monitoring",
        "soc|blue team|log analysis|incident response|detection engineering",
        "Turn approved synthetic audit events into useful alerts with clear review instructions.",
        "Log normalization|Triage|False positives",
        [
            ["Normalize safe events","Audit fields|Redaction","Convert mock sign-in events into a consistent format without storing sensitive values.",3],
            ["Design one useful alert","Thresholds|Context","Flag a fictional account's unusual activity and include an explanation for a reviewer.",5],
            ["Tune reviewer workload","False positives|Runbooks","Assess benign examples that triggered alerts and improve the triage note.",4],
        ], [
            ["login-watch","Sign-in review desk","logs|sign in|alerts","Separate routine and unexpected events in synthetic logs and write a reviewer checklist."],
            ["asset-watch","Asset change monitor","asset inventory|change tracking","Compare two fictional device inventories and flag unexpected ownership changes."],
        ], "https://www.nist.gov/cyberframework"),
    "secure-development": _track(
        "Secure software design",
        "application security|secure coding|appsec|privacy engineering|access control",
        "Make common mistakes less likely by design and verify boundaries with ordinary correctness tests.",
        "Least privilege|Data minimization|Access tests",
        [
            ["Map sensitive data","Data inventory|Retention","Draw where a demo app stores information and remove one unnecessary field.",3],
            ["Define access rules","Ownership|Roles","Write and implement a small access matrix for two users and one reviewer.",5],
            ["Verify safe defaults","Permission tests|Logging","Test allowed and denied operations and ensure logs contain no private payloads.",4],
        ], [
            ["notes-permissions","Private notes permissions","notes|permissions","Build local note-sharing role checks and show that another demo user cannot read private notes."],
            ["form-retention","Form retention planner","privacy|retention","Track data purpose and expiry dates for example forms, then test a deletion workflow."],
        ], "https://cheatsheetseries.owasp.org/"),
})

DOMAINS["cloud"] = _domain("Cloud infrastructure & reliability", "cloud|devops|platform engineering|sre|infrastructure|cloud engineering",
    "Make a service reproducible and learn how to tell when it is unhealthy.", {
    "infrastructure": _track(
        "Deployment engineering",
        "deployment|containers|docker|infrastructure as code|ci cd",
        "Package and configure a small service so another developer can run it predictably.",
        "Configuration|Containers|Health checks",
        [
            ["Separate configuration","Environment variables|Defaults","Make one app run in development and test without secrets in source.",3],
            ["Build the release","Reproducible builds|Smoke checks","Package a tiny service and write a one-command local startup check.",5],
            ["Rehearse a rollback","Versioned artifacts|Recovery","Switch a test service back to a known-good build and document which data survives.",4],
        ], [
            ["local-release","Local release kit","release|deployment kit","Create a repeatable release and rollback workflow for a toy API without needing a cloud account."],
            ["preview-env","Preview environment","preview|environment","Start an isolated test environment and verify it can be removed without touching persistent data."],
        ], "https://docs.docker.com/"),
    "reliability": _track(
        "Site reliability",
        "observability|monitoring|sre|service reliability|telemetry",
        "Find what users experience during a service problem, not just whether a process is running.",
        "Telemetry|Service objectives|Runbooks",
        [
            ["Choose user signals","Latency|Errors","Define successful requests for a small service and capture one normal trace.",3],
            ["Instrument a request","Metrics|Tracing","Connect a slow response to a labeled processing step in a local demo.",5],
            ["Rehearse recovery","Failure scenarios|Incident notes","Simulate a benign local dependency delay and document detection and recovery.",4],
        ], [
            ["latency-notebook","Latency notebook","latency|tracing","Visualize request duration and distinguish a slow dependency from a slow handler."],
            ["uptime-desk","Service health desk","uptime|health dashboard","Build a basic health view with an operator checklist and an incident timeline."],
        ], "https://opentelemetry.io/docs/"),
})

DOMAINS["frontend"] = _domain("Frontend engineering", "frontend|front end|web development|web design|ui engineering|javascript",
    "Build interfaces that help someone complete a task with a pointer, keyboard, or small screen.", {
    "interactive-ui": _track(
        "Interactive interfaces",
        "interactive websites|animation|motion design|ui development|creative coding",
        "Use motion and interaction to explain state rather than hide it.",
        "State modeling|Keyboard controls|Reduced motion",
        [
            ["Sketch the interaction","States|Focus order","Draw the idle, selected, loading, and empty states for one screen.",3],
            ["Implement the interaction","DOM events|Accessible names","Build an image-led selector reachable by keyboard, pointer, and touch.",5],
            ["Test without motion","Focus restoration|Motion preferences","Demonstrate that the same task works without animation or a mouse.",4],
        ], [
            ["museum-selector","Museum selector","gallery|carousel","Build an exhibit gallery where selecting a work opens its story and returning restores the selection."],
            ["transit-board","Live departures board","departures|transit","Build a departures board that explains updates without flashing or moving a reader's focus."],
        ], "https://developer.mozilla.org/en-US/docs/Learn_web_development"),
    "web-performance": _track(
        "Web performance",
        "performance|web vitals|speed optimization|loading speed",
        "Reduce delays that matter on real devices by measuring before changing the code.",
        "Profiling|Asset budgets|Loading strategy",
        [
            ["Record a baseline","Network throttling|Interaction timing","Record one reproducible slow load on a representative page.",3],
            ["Fix the main bottleneck","Image sizing|Critical resources","Ship one targeted change and compare the same trace before and after.",5],
            ["Prevent regressions","Budgets|Tradeoffs","Set an asset-size budget and record the visual quality tradeoff.",4],
        ], [
            ["photo-fast","Fast photo essay","photos|photo essay","Deliver responsive images that remain sharp without blocking the first headline."],
            ["list-fast","Fast catalog list","catalog list|long list","Keep a long product list responsive and show measurements from the same device conditions."],
        ], "https://web.dev/learn/performance"),
})

DOMAINS["ux"] = _domain("User experience design", "ux|user experience|ui ux|ux design|design research|human centered design",
    "Understand where a person gets stuck, then prototype and test a clearer path.", {
    "research": _track(
        "User research",
        "interviews|ux research|user research|usability testing",
        "Use observed behavior and carefully worded questions to challenge assumptions.",
        "Research questions|Interviews|Synthesis",
        [
            ["Plan a small study","Consent|Non-leading questions","Write a discussion guide and explain what the study cannot establish.",3],
            ["Observe a task","Note taking|Task prompts","Conduct consented sessions or rehearse with clearly labeled fictional transcripts.",5],
            ["Synthesize evidence","Observation vs inference|Prioritization","Create a findings sheet linking each proposed change to the underlying observation.",4],
        ], [
            ["signup-study","Sign-up study","signup|onboarding study","Observe a fictional sign-up flow and test whether revised labels reduce hesitation."],
            ["library-study","Library wayfinding study","wayfinding|library research","Study how people look for a book and propose one navigation change."],
        ], "https://www.gov.uk/service-manual/user-research"),
    "interaction-design": _track(
        "Interaction design",
        "wireframes|prototyping|interaction design|user flows|figma",
        "Design how a person moves between screens, including mistakes and interruptions.",
        "Task flows|Prototypes|Accessible patterns",
        [
            ["Map the task","Entry points|Error states","List the decisions needed to complete one ordinary task.",3],
            ["Prototype the hard step","Feedback|Recovery","Build a clickable prototype including an error and a way back.",5],
            ["Compare two versions","Task success|Design rationale","Record what changed after a small usability check and what still needs testing.",4],
        ], [
            ["return-flow","Return request flow","returns|refund form","Design a clear prototype for returning the correct item from a multi-item order."],
            ["appointment-flow","Appointment change flow","appointments|reschedule","Let someone reschedule an appointment without losing the original slot on an error."],
        ], "https://design-system.service.gov.uk/"),
})

DOMAINS["mobile"] = _domain("Mobile development", "mobile|mobile development|app development|android apps|ios apps|phone apps",
    "Build for small screens, interrupted sessions, offline use, and touch input.", {
    "android": _track(
        "Native Android",
        "android|kotlin|jetpack compose|native android",
        "Use native UI and local storage to keep a phone app useful between sessions.",
        "Kotlin|Compose UI|Local persistence",
        [
            ["Build a small screen","UI state|Input controls","Capture a simple entry and show blank and populated states.",4],
            ["Keep data offline","Local storage|State restoration","Close and reopen the app without losing a saved entry.",6],
            ["Check on a small display","Font scaling|Accessibility labels","Run the key task on a small screen with large text enabled.",4],
        ], [
            ["field-notes","Field notes","offline notes|field notes","Collect short observations offline, edit them, and restore the last viewed entry."],
            ["habit-log","Daily practice log","habits|practice log","Log sessions locally and show a useful empty state on the first day."],
        ], "https://developer.android.com/develop"),
    "cross-platform": _track(
        "Cross-platform apps",
        "flutter|cross platform|multi platform|dart|ios and android",
        "Keep one shared task flow usable across mobile layouts and platforms.",
        "Responsive layouts|Navigation|Device testing",
        [
            ["Map navigation","Back behavior|Routes","Define the back path from each screen before building it.",3],
            ["Build the shared flow","Layout constraints|Forms","Create an editable list-detail flow that works at two screen sizes.",6],
            ["Verify the platform edges","Safe areas|Input methods","Document which device behaviors you tested and which need a real phone.",4],
        ], [
            ["packing-list","Travel packing list","travel|packing","Create reusable packing lists with tap-friendly controls and persistent progress."],
            ["field-guide","Pocket field guide","field guide|guide","Browse offline entries across phone and tablet layouts without losing the selected item."],
        ], "https://docs.flutter.dev/"),
})

DOMAINS["product"] = _domain("Product management", "product|product management|product manager|product strategy|product discovery",
    "Decide what is worth building and what evidence could change that decision.", {
    "discovery": _track(
        "Product discovery",
        "customer discovery|product discovery|problem interviews|product ideas",
        "Investigate an actual user problem before committing to a solution.",
        "Problem framing|Assumption mapping|Prototypes",
        [
            ["Identify an unmet need","Jobs to be done|Alternatives","Write a one-page problem brief and list what people do instead today.",3],
            ["Test the riskiest assumption","Concept tests|Interview bias","Build a paper prototype and specify a result that would make you change course.",4],
            ["Make a decision","Evidence quality|Scope","Explain whether to build, change, or stop and what uncertainty remains.",3],
        ], [
            ["pickup-pilot","Local pickup pilot","pickup|local shops","Test whether clearer pickup instructions help a fictional shop before building notifications."],
            ["club-signup","Club sign-up concept","club|student club","Study the path to a first club meeting and prototype one change to that path."],
        ], "https://www.gov.uk/service-manual/agile-delivery/how-the-discovery-phase-works"),
    "product-analytics": _track(
        "Product analytics",
        "funnels|retention|activation|product metrics|experiments",
        "Define a meaningful behavior and distinguish a useful signal from a misleading metric.",
        "Event design|Cohorts|Interpretation",
        [
            ["Specify success","Events|Denominators","Write a measurement plan for a single user journey.",3],
            ["Analyze the journey","Funnels|Cohorts","Compare two synthetic cohorts and inspect missing events.",5],
            ["Choose a next test","Guardrails|Confounding","Recommend one test and name a plausible alternative explanation for the pattern.",4],
        ], [
            ["onboarding-funnel","Onboarding investigation","onboarding analytics|activation","Find the largest measured drop in a mock onboarding flow and check instrumentation before proposing a fix."],
            ["return-patterns","Return visit patterns","retention|return visits","Compare repeat usage by signup week and explain why a small cohort can mislead."],
        ], "https://www.gov.uk/service-manual/measuring-success"),
})

DOMAINS["operations"] = _domain("Business & service operations", "operations|business operations|business|non tech|non technical|process management|service operations",
    "Improve the everyday handoffs that keep a service working, with or without code.", {
    "process-improvement": _track(
        "Process improvement",
        "process improvement|operations management|workflow mapping|lean|bottlenecks",
        "Find where time is lost and test a practical change before reorganizing the whole process.",
        "Process mapping|Queue tracking|Pilot design",
        [
            ["Observe the process","Cycle time|Wait time","Map one routine and distinguish time spent working from waiting.",3],
            ["Identify the constraint","Queues|Rework","Use sample timestamps to locate a recurring delay and check for missing data.",4],
            ["Run a small pilot","Before and after|Guardrails","Design a reversible change with a measurement plan and a clear stopping rule.",4],
        ], [
            ["dispatch-board","Dispatch handoff board","dispatch|handoff","Create a lightweight handoff system for a fictional delivery team and track missed steps."],
            ["stock-intake","Stock intake checklist","stock intake|inventory counts","Test whether a redesigned receiving checklist reduces repeated corrections in sample entries."],
        ], "https://www.nist.gov/baldrige"),
    "service-design": _track(
        "Service design",
        "service blueprint|service design|customer journey|service improvement",
        "Connect what a customer experiences with the backstage work that makes it happen.",
        "Journey mapping|Service blueprints|Handoffs",
        [
            ["Map the journey","Touchpoints|Customer needs","Describe the experience from first contact through resolution.",3],
            ["Map backstage work","Roles|Dependencies","Draw which team or record supports each visible step and mark one friction point.",4],
            ["Prototype a better handoff","Ownership|Service recovery","Rehearse a normal request and an exception with the revised handoff.",4],
        ], [
            ["help-desk-map","Help desk blueprint","help desk|service blueprint","Map an enquiry from arrival to resolution and make ownership visible at every handoff."],
            ["repair-journey","Repair service journey","repairs|repair desk","Follow a sample repair through intake, status updates, and collection; design an alternative when a part is delayed."],
        ], "https://www.gov.uk/service-manual/design"),
})

# === SkillPath V4 student and career expansion ===

# Categorize original fields alongside the new student-facing areas.
for _key, _group in {'agentic-ai': 'Technology & computing',
 'llm-rag': 'Technology & computing',
 'applied-ml': 'Technology & computing',
 'data': 'Technology & computing',
 'backend': 'Technology & computing',
 'cybersecurity': 'Technology & computing',
 'cloud': 'Technology & computing',
 'frontend': 'Technology & computing',
 'ux': 'Creative arts & design',
 'mobile': 'Technology & computing',
 'product': 'Commerce & business',
 'operations': 'Commerce & business'}.items():
    DOMAINS[_key]["group"] = _group

from pathlib import Path as _CatalogPath
import json as _catalog_json
DOMAINS.update(_catalog_json.loads(_CatalogPath(__file__).with_name("catalog_v4.json").read_text(encoding="utf-8")))
