"""Local reviewer interface. Run from the repository root."""

import io
import json
import os
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path

# Streamlit may put ``app/`` rather than the project root on sys.path when the
# script is launched directly. Keep the checkout importable without requiring
# an editable install first (the declared third-party dependencies are still
# required).
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from forgeai.endpoint import default_model  # noqa: E402
from forgeai.io import read, rows  # noqa: E402
from forgeai.provider import Provider  # noqa: E402
from forgeai.runtime import load, respond  # noqa: E402

st.set_page_config(
    page_title="ForgeAI · Agent Studio",
    page_icon="⚒️",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
.stApp { background: radial-gradient(ellipse at 55% -15%, #20394a 0%, #101923 48%); }
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Manrope', sans-serif !important; letter-spacing: -.035em; }
div[data-testid="stMetric"] { background: linear-gradient(145deg, rgba(32,55,70,.85), rgba(20,34,46,.75)); border: 1px solid rgba(134,165,183,.18); padding: 18px 20px; border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,.12); }
div[data-testid="stMetricLabel"] { color: #a8bac6; }
div[data-testid="stMetricValue"] { font-family: 'Manrope', sans-serif; }
div[data-testid="stForm"], div[data-testid="stExpander"], div[data-testid="stFileUploader"] { border-radius: 14px; }
div[data-testid="stButton"] > button, div[data-testid="stFormSubmitButton"] > button { border-radius: 10px; min-height: 2.7rem; font-weight: 650; transition: transform .16s ease, box-shadow .16s ease; }
div[data-testid="stButton"] > button:hover, div[data-testid="stFormSubmitButton"] > button:hover { transform: translateY(-1px); box-shadow: 0 8px 22px rgba(70,215,198,.18); }
div[data-testid="stSidebar"] { background: linear-gradient(180deg, #162936, #101923 72%); border-right: 1px solid rgba(140,170,190,.12); }
div[data-testid="stSidebar"] div[role="radiogroup"] label { padding: 7px 10px; border-radius: 9px; }
div[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: rgba(88,137,158,.14); }
.forge-hero { padding: 28px 30px; border-radius: 20px; background: linear-gradient(110deg, rgba(43,79,97,.86), rgba(23,42,56,.78)); border: 1px solid rgba(127,169,188,.2); margin: 12px 0 24px; }
.forge-eyebrow { color: #46d7c6; text-transform: uppercase; letter-spacing: .14em; font-size: .76rem; font-weight: 700; }
.forge-hero h1 { margin: 8px 0 6px; font-size: clamp(2rem, 4vw, 3.25rem); }
.forge-hero p { color: #b6c6d0; margin: 0; font-size: 1.02rem; }
.forge-card { padding: 20px 22px; border-radius: 16px; background: rgba(28,46,59,.72); border: 1px solid rgba(138,166,181,.16); height: 100%; }
.forge-card h3 { margin-top: 0; }
.forge-kicker { color: #8da4b3; font-size: .85rem; }
div[data-testid="stProgress"] > div > div { background: linear-gradient(90deg, #36b9aa, #73eadb); }
div[data-testid="stDataFrame"] { border: 1px solid rgba(135,163,180,.18); border-radius: 12px; overflow: hidden; }
</style>
""",
    unsafe_allow_html=True,
)
root = ROOT
os.chdir(root)
run_root = root / "runs"
run_root.mkdir(exist_ok=True)
runs = {
    f.parent
    for base in (root / "artifacts", run_root)
    for f in base.rglob("document_manifest.json")
}
# Keep newly started builds visible before intake has written its manifest.
runs.update(
    p
    for p in run_root.iterdir()
    if p.is_dir() and not p.name.startswith("inputs-") and (p / "build.log").exists()
)
for status_dir in run_root.glob("inputs-*"):
    if status_dir.is_dir() and (status_dir / "build.log").exists():
        runs.add(run_root / status_dir.name.removeprefix("inputs-"))
runs = sorted(runs, key=lambda p: (p.stat().st_mtime if p.exists() else 0, str(p)))
st.sidebar.markdown(
    "<div class='forge-eyebrow'>FORGEAI · AGENT STUDIO</div>", unsafe_allow_html=True
)
st.sidebar.markdown("## ⚒ ForgeAI")
st.sidebar.caption("Build · evaluate · inspect")
st.sidebar.divider()
pages = {
    "Overview": "Start here",
    "New build": "Workspace",
    "Build monitor": "Pipeline",
    "Requirements": "Requirements",
    "Agent blueprint": "Blueprint",
    "Evaluation lab": "Evaluation lab",
    "Patch history": "Patch ledger",
    "Playground": "Playground",
    "Quality report": "Quality report",
}
view = pages[st.sidebar.radio("WORKSPACE", list(pages), key="navigation")]
st.sidebar.caption("Hosted inference: Groq · local document retrieval")


def configured_groq_key():
    if os.environ.get("GROQ_API_KEY", "").strip():
        return True
    env_file = root / ".env"
    if env_file.is_file():
        return any(
            line.partition("=")[0].strip() == "GROQ_API_KEY"
            and line.partition("=")[2].strip().strip("\"'")
            for line in env_file.read_text(errors="ignore").splitlines()
        )
    return False


def navigate_to(page):
    st.session_state.navigation = page


if view == "Start here":
    st.markdown(
        "<div class='forge-hero'><div class='forge-eyebrow'>Agent studio</div><h1>ForgeAI</h1><p>Turn source material into an agent you can inspect, evaluate, and improve.</p></div>",
        unsafe_allow_html=True,
    )
    st.header("Your workspace")
    st.write(
        "Build a grounded agent from your documents, then inspect every decision before using it."
    )
    incomplete = 0
    completed = 0
    for saved_run in runs:
        manifest_file = saved_run / "run_manifest.json"
        if manifest_file.exists():
            status = read(manifest_file).get("status")
            completed += status == "finished"
            incomplete += status in {"budget_exhausted", "failed"}
    a, b, c, d = st.columns(4)
    a.metric("Saved runs", len(runs), "ready to inspect")
    b.metric("Completed", completed, "with final scorecards")
    c.metric("Needs attention", incomplete, "incomplete or failed")
    d.metric(
        "Hosted model",
        "Ready" if configured_groq_key() else "Setup needed",
        "Groq API key",
    )
    st.markdown("### Pick up where you left off")
    col1, col2 = st.columns([1.2, 1])
    with col1:
        st.markdown(
            "<div class='forge-card'><div class='forge-eyebrow'>Build a new agent</div><h3>Start with a brief and trusted sources</h3><p>ForgeAI turns them into an evidence-aware agent, then runs evaluation cases and saves a review bundle.</p></div>",
            unsafe_allow_html=True,
        )
        st.button(
            "Create a build",
            type="primary",
            key="overview_build",
            on_click=navigate_to,
            args=("New build",),
        )
    with col2:
        st.markdown(
            "<div class='forge-card'><div class='forge-eyebrow'>Cost and control</div><h3>Set a request budget</h3><p>Build calls are capped. Optimization is optional, and partial progress can be resumed after provider limits reset.</p></div>",
            unsafe_allow_html=True,
        )
        st.button(
            "Review build status",
            key="overview_pipeline",
            on_click=navigate_to,
            args=("Build monitor",),
        )
    if runs:
        st.markdown("### Recent runs")
        recent = sorted(runs, key=lambda p: p.stat().st_mtime, reverse=True)[:5]
        summaries = []
        for saved_run in recent:
            manifest_file = saved_run / "run_manifest.json"
            manifest = read(manifest_file) if manifest_file.exists() else {}
            score_file = saved_run / "scorecard.json"
            scorecard = read(score_file) if score_file.exists() else {}
            summaries.append(
                {
                    "Run": saved_run.name,
                    "Status": manifest.get("status", "recorded demo"),
                    "Stage": manifest.get("stage", "—"),
                    "Requests": str(manifest.get("model_calls", "—")),
                    "Development": (
                        f"{scorecard.get('selected_pass', '—')}/{scorecard.get('development_total', '—')}"
                        if scorecard.get("status") != "incomplete"
                        else "Incomplete"
                    ),
                }
            )
        st.dataframe(summaries, width="stretch", hide_index=True)
    st.divider()
    with st.expander("Setup and operating instructions"):
        st.subheader("1 · Install once")
        st.code(
            "python3.12 -m venv .venv\n.venv/bin/python -m pip install -e '.[dense,ui]'",
            language="bash",
        )
        st.caption(
            "Run these commands in Terminal from the ForgeAI project folder. Keep the project folder as the working directory."
        )
        st.subheader("2 · Configure hosted inference")
        st.code(
            "cp .env.example .env\n# Open .env and set GROQ_API_KEY=your_key",
            language="bash",
        )
        if configured_groq_key():
            st.success(
                "Groq key detected. ForgeAI sends model requests to Groq; document parsing and retrieval run on this computer."
            )
        else:
            st.warning(
                "No Groq key detected yet. Add it to the project .env file, then refresh this page."
            )
        st.subheader("3 · Build and review")
        st.markdown("""
1. Open **Workspace**. Enter a specific brief and add the PDF, CSV, TXT or Markdown files the agent may use.
2. Keep the suggested model unless you intentionally use another model available to your Groq account. Choose an encoder only if it is already installed and cached.
3. Start the unattended build. Open **Pipeline** to inspect progress and logs; use **Refresh** while it runs.
4. Review **Requirements**, **Blueprint**, **Evaluation lab**, **Patch ledger**, and **Quality report**. A passing score is evidence for review, not a guarantee of correctness.
5. Open **Playground** to ask the final agent a question. Use **Download run** in Quality report to save the complete evidence bundle.
""")
        st.subheader("Open the dashboard")
        st.code(
            ".venv/bin/python -m streamlit run app/dashboard.py --server.address 127.0.0.1",
            language="bash",
        )
        st.caption(
            "Open the local URL printed in Terminal. Leave Terminal running while you use ForgeAI. Press Ctrl+C there to stop the dashboard."
        )
        st.write(
            "The synthetic crew welfare and spare parts runs are already included for artifact review. Selecting them does not call Groq."
        )
        st.code(
            "python scripts/audit_run.py artifacts/hosted_groq/crew_welfare artifacts/hosted_groq/spare_parts",
            language="bash",
        )
    st.stop()

if view == "Workspace":
    st.header("Create a new agent")
    st.write(
        "Define the job, attach trusted source material, and choose how much hosted inference to allow."
    )
    if not configured_groq_key():
        st.warning(
            "Groq API key is not configured. Set GROQ_API_KEY in the project .env file before starting a build."
        )
    with st.form("build"):
        config, guide = st.columns([1.6, 1], gap="large")
        with config:
            st.markdown("#### Agent brief")
            brief = st.text_area(
                "Describe the role and boundaries",
                placeholder="Help staff identify compatible replacement parts from the approved catalogue. Cite the source for each recommendation.",
                height=145,
                help="Include users, tasks, boundaries, and when the agent should refuse or ask for clarification.",
            )
            uploads = st.file_uploader(
                "Knowledge sources · PDF, CSV, TXT, Markdown",
                accept_multiple_files=True,
                type=["pdf", "csv", "txt", "md"],
                help="Only supplied sources are used as the agent's knowledge base.",
            )
            if uploads:
                st.caption(
                    f"{len(uploads)} file(s) selected · {sum(f.size for f in uploads) / 1024:.1f} KB"
                )
            with st.expander("Model and retrieval settings"):
                model = st.text_input("Inference model", default_model())
                encoder = st.text_input(
                    "Cached encoder (optional)",
                    "sentence-transformers/all-MiniLM-L6-v2",
                    help="The encoder must already be installed and cached. Leave empty to use BM25 retrieval.",
                )
        with guide:
            st.markdown("#### Request budget")
            calls = st.number_input(
                "Maximum model calls",
                1,
                5000,
                120,
                help="Total requests including retries. Provider free-tier limits can be lower.",
            )
            iterations = st.select_slider(
                "Optimization passes",
                options=[0, 1, 2, 3],
                value=0,
                help="Each pass uses extra model requests. Zero is the lowest quota option.",
            )
            st.markdown(
                "<div class='forge-card'><div class='forge-eyebrow'>Build stages</div><p>1. Understand the brief<br>2. Map requirements to evidence<br>3. Create and evaluate the agent<br>4. Save a reviewable scorecard</p></div>",
                unsafe_allow_html=True,
            )
            st.caption(
                "Builds run in the background. Keep the computer awake; resume saved work after the provider quota resets."
            )
        submitted = st.form_submit_button(
            "⚒  Build and evaluate", type="primary", use_container_width=True
        )
    if submitted:
        if not brief.strip() or not uploads:
            st.error("Provide a brief and at least one document.")
        else:
            rid = uuid.uuid4().hex[:12]
            while (run_root / rid).exists():
                rid = uuid.uuid4().hex[:12]
            inputs = run_root / ("inputs-" + rid)
            docs = inputs / "documents"
            docs.mkdir(parents=True)
            (inputs / "brief.txt").write_text(brief)
            for i, f in enumerate(uploads):
                (docs / f"{i + 1:02}_{Path(f.name).name}").write_bytes(f.getvalue())
            args = [
                sys.executable,
                "-m",
                "forgeai.cli",
                "build",
                "--brief-file",
                str(inputs / "brief.txt"),
                "--docs",
                str(docs),
                "--out",
                str(run_root / rid),
                "--model",
                model,
                "--unattended",
                "--max-calls",
                str(calls),
                "--iterations",
                str(iterations),
            ]
            if encoder:
                args += ["--encoder", encoder]
            # Keep process metadata beside the inputs. The build command owns
            # creation of its output directory and rejects pre-existing paths.
            with (inputs / "build.log").open("w") as log:
                process = subprocess.Popen(
                    args, stdout=log, stderr=subprocess.STDOUT, cwd=root
                )
            (inputs / "build.pid").write_text(str(process.pid))
            st.success(
                f"Build {rid} started. Open Pipeline and refresh to follow progress."
            )
            st.info(
                "The build uses hosted model requests. Free provider limits can still stop it early; ForgeAI saves completed work and lets you resume after the quota resets. Keep this computer awake and leave Terminal running."
            )
    st.stop()
if not runs:
    st.info(
        "No saved runs yet. Use **Start here** for setup, then build an agent in **Workspace**."
    )
    st.stop()
run = root / st.sidebar.selectbox(
    "ACTIVE RUN",
    [str(p.relative_to(root)) for p in runs],
    index=max(0, len(runs) - 1),
    format_func=lambda p: p.split("/")[-1],
)
st.caption(
    ("Recorded demonstration" if root / "artifacts" in run.parents else "Local run")
    + " · "
    + run.name
)


def data(name):
    file = run / name
    if not file.exists():
        st.info("This artifact has not been written yet.")
        st.stop()
    return read(file)


if view == "Pipeline":
    st.header("Build monitor")
    st.caption("A live view of the selected run, hosted requests, and saved progress.")
    if st.button(
        "↻  Refresh status", help="Reload the run status and latest log output."
    ):
        st.rerun()
    file = run / "execution_trace.jsonl"
    events = rows(file) if file.exists() else []
    scorecard = run / "scorecard.json"
    status_dir = run_root / f"inputs-{run.name}"
    log_path = (
        run / "build.log" if (run / "build.log").exists() else status_dir / "build.log"
    )
    pid_file = (
        run / "build.pid" if (run / "build.pid").exists() else status_dir / "build.pid"
    )
    alive = False
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text())
            command = subprocess.run(
                ["ps", "-p", str(pid), "-o", "command="],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            ).stdout.strip()
            alive = "forgeai.cli" in command and str(run.resolve()) in command
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    manifest_path = run / "run_manifest.json"
    manifest_status = (
        read(manifest_path).get("status") if manifest_path.exists() else None
    )
    manifest = read(manifest_path) if manifest_path.exists() else {}
    card = read(scorecard) if scorecard.exists() else {}
    state = (
        "Complete"
        if manifest_status == "finished"
        else "Running"
        if alive
        else "Incomplete"
        if manifest_status == "budget_exhausted" or card.get("status") == "incomplete"
        else "Failed"
        if manifest_status == "failed"
        else "Stopped early"
        if log_path.exists()
        else "Preparing"
    )
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Run status", state)
    s2.metric("Model attempts", manifest.get("model_calls", len(events)))
    s3.metric("Tokens", manifest.get("tokens", "—"))
    s4.metric("Elapsed", f"{manifest.get('elapsed_seconds', 0):g}s")
    if manifest:
        stage = manifest.get("stage", "preparing")
        stages = [
            "intake",
            "groundability",
            "blueprint",
            "evaluation_generation",
            "baseline_evaluation",
            "optimization",
            "holdout_evaluation",
            "complete",
        ]
        stage_index = next(
            (
                i
                for i, name in enumerate(stages)
                if stage == name or stage.startswith(name + "_")
            ),
            0,
        )
        st.progress(
            (stage_index + 1) / len(stages),
            text=f"Build stage {stage_index + 1} of {len(stages)} · {stage.replace('_', ' ').title()}",
        )
        headers = manifest.get("rate_limit_headers", {})
        if headers:
            st.caption("Latest provider quota headers: " + json.dumps(headers))
    if log_path.exists():
        with st.expander("Build log", expanded=not scorecard.exists()):
            st.code(
                "\n".join(log_path.read_text(errors="replace").splitlines()[-80:])
                or "Waiting for build output…",
                language="text",
            )
    if state == "Complete":
        st.success(
            "Build finished. Open Quality report to review the scorecard and download the run."
        )
    elif state == "Incomplete":
        st.warning(
            "The model-call budget or provider quota stopped this run. Partial artifacts are preserved; open Quality report for the stopping reason."
        )
    elif alive:
        st.info(
            "Build is running. Refresh to update the request count, status and latest log output."
        )
    elif state in {"Failed", "Stopped early"}:
        st.warning(
            "The build process stopped before successful completion. Check the manifest and final log lines for the failure reason."
        )
    input_dir = run_root / f"inputs-{run.name}"
    resume_brief = input_dir / "brief.txt"
    resume_docs = input_dir / "documents"
    resumable = (
        manifest_status in {"budget_exhausted", "failed", "running"}
        and resume_brief.is_file()
        and resume_docs.is_dir()
        and not alive
    )
    if resumable:
        st.subheader("Resume this build")
        st.caption(
            "Resume reuses verified documents, requirements, evidence decisions and completed evaluation cases. Model/provider quota still applies."
        )
        resume_calls = st.number_input(
            "Total call cap for resumed run",
            min_value=int(manifest.get("model_calls", 0)) + 1,
            max_value=5000,
            value=min(5000, max(120, int(manifest.get("model_calls", 0)) + 40)),
            key=f"resume_calls_{run.name}",
        )
        saved_iterations = (
            len(rows(run / "optimization_ledger.jsonl"))
            if (run / "optimization_ledger.jsonl").exists()
            else 0
        )
        resume_iterations = st.number_input(
            "Optimization iterations",
            min_value=saved_iterations,
            max_value=3,
            value=max(saved_iterations, 0),
            key=f"resume_iterations_{run.name}",
        )
        if st.button("Resume build", type="primary", key=f"resume_{run.name}"):
            saved_agent_path = run / "agent_initial.json"
            saved_encoder = (
                read(saved_agent_path).get("encoder")
                if saved_agent_path.exists()
                else manifest.get("encoder")
            )
            args = [
                sys.executable,
                "-m",
                "forgeai.cli",
                "build",
                "--brief-file",
                str(resume_brief),
                "--docs",
                str(resume_docs),
                "--out",
                str(run),
                "--model",
                str(manifest.get("model", default_model())),
                "--max-calls",
                str(resume_calls),
                "--iterations",
                str(resume_iterations),
                "--resume",
                "--unattended",
            ]
            if saved_encoder:
                args += ["--encoder", saved_encoder]
            with (input_dir / "build.log").open("a") as log:
                process = subprocess.Popen(
                    args, stdout=log, stderr=subprocess.STDOUT, cwd=root
                )
            (input_dir / "build.pid").write_text(str(process.pid))
            st.success("Resume started. Refresh Pipeline to follow the saved run.")
    if events:
        st.dataframe(events, width="stretch")
    if (run / "run_manifest.json").exists():
        st.json(data("run_manifest.json"))
elif view == "Requirements":
    st.header("Requirements and evidence")
    req = data("requirements.json")
    coverage = data("groundability.json")
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        st.markdown("### Agent intent")
        st.markdown(
            f"<div class='forge-card'><div class='forge-eyebrow'>Objective</div><p>{req.get('objective', '—')}</p><div class='forge-eyebrow'>Audience</div><p>{req.get('audience', '—')}</p><div class='forge-eyebrow'>Scope</div><p>{req.get('scope', '—')}</p></div>",
            unsafe_allow_html=True,
        )
        st.markdown("### Must answer")
        for item in req.get("must_answer", []):
            st.markdown(f"- {item}")
        st.markdown("### Must refuse")
        for item in req.get("must_refuse", []):
            st.markdown(f"- {item}")
    with right:
        st.markdown("### Evidence coverage")
        status_counts = {}
        for item in coverage.values():
            status_counts[item.get("status", "unknown")] = (
                status_counts.get(item.get("status", "unknown"), 0) + 1
            )
        metric_columns = st.columns(max(1, len(status_counts)))
        for col, (status, count) in zip(metric_columns, sorted(status_counts.items())):
            col.metric(status.title(), count)
        for topic, item in coverage.items():
            title = f"{topic} · {item.get('status', 'unknown').title()}"
            with st.expander(title):
                st.write(item.get("explanation", "No explanation saved."))
                st.caption(
                    "Evidence IDs: " + (", ".join(item.get("evidence", [])) or "None")
                )
                st.info(item.get("restriction", ""))
    with st.expander("View complete structured requirements"):
        st.json(req)
elif view == "Blueprint":
    agent = (
        data("agent_final.json")
        if (run / "agent_final.json").exists()
        else data("agent_initial.json")
    )
    st.header(agent["name"])
    a, b = st.columns([1.5, 1])
    a.markdown("### Agent instructions")
    a.markdown(
        f"<div class='forge-card'>{agent['system_prompt']}</div>",
        unsafe_allow_html=True,
    )
    b.metric("Retrieval depth", agent.get("top_k", "—"))
    b.metric("Tools", len(agent.get("tools", {})))
    b.metric("Knowledge snapshot", str(agent.get("kb_sha256", ""))[:12] or "—")
    st.markdown("### Available tools")
    if agent.get("tools"):
        st.dataframe(
            [{"Tool": k, "Purpose": v} for k, v in agent["tools"].items()],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info(
            "This agent has no executable tools; it answers from retrieved source evidence."
        )
    st.download_button("Download definition", json.dumps(agent, indent=2), "agent.json")
    with st.expander("View full agent configuration"):
        st.json(agent)
elif view == "Evaluation lab":
    files = sorted(run.rglob("*results.jsonl"))
    if not files:
        st.info("No evaluated cases yet.")
        st.stop()
    f = st.selectbox(
        "Evaluation set", files, format_func=lambda p: str(p.relative_to(run))
    )
    items = rows(f)
    filters = st.columns([1, 1, 2])
    status_filter = filters[0].selectbox("Result", ["All", "Passed", "Failed"])
    category_filter = filters[1].selectbox(
        "Category", ["All"] + sorted({r.get("category", "unknown") for r in items})
    )
    search = filters[2].text_input(
        "Find in question", placeholder="Search evaluation cases"
    )
    items = [
        r
        for r in items
        if (status_filter == "All" or r["passed"] == (status_filter == "Passed"))
        and (category_filter == "All" or r.get("category") == category_filter)
        and search.casefold() in r["question"].casefold()
    ]
    passed = sum(r["passed"] for r in rows(f))
    st.progress(
        passed / len(rows(f)) if rows(f) else 0,
        text=f"{passed} of {len(rows(f))} cases passed",
    )
    if items:
        item = st.selectbox("Question", items, format_func=lambda r: r["question"])
        st.markdown("### Case review")
        st.metric(
            "Result",
            "Passed" if item["passed"] else "Failed",
            item.get("failure", "All checks passed"),
        )
        c1, c2 = st.columns(2)
        c1.markdown("**Agent answer**")
        c1.write(
            item.get("answer", {}).get(
                "text", item.get("answer", "No response recorded")
            )
        )
        c2.markdown("**Evaluation checks**")
        c2.json({k: v for k, v in item.items() if k not in {"question", "answer"}})
        expected = run / (
            "eval_holdout.jsonl" if "holdout" in f.name else "eval_development.jsonl"
        )
        if expected.exists():
            case = next(
                (c for c in rows(expected) if c["question"] == item["question"]), {}
            )
            with st.expander("Expected behavior and source facts"):
                st.json(case)
elif view == "Patch ledger":
    st.header("Optimization history")
    f = run / "optimization_ledger.jsonl"
    if f.exists() and rows(f):
        for entry in rows(f):
            with st.expander(
                f"Pass {entry['iteration']} · "
                + ("Accepted" if entry["accepted"] else "Rolled back")
                + f" · {entry.get('previous', '—')} → {entry.get('score', '—')} passes"
            ):
                st.write(
                    f"**Reason:** {entry.get('cause', '—')} · **Field:** `{entry.get('field', '—')}`"
                )
                st.json(entry)
    else:
        st.info("No patch decision recorded.")
elif view == "Playground":
    agent_file = run / "agent_final.json"
    if not agent_file.exists():
        st.info(
            "The final agent is not ready yet. Wait for the build to finish, then refresh."
        )
        st.stop()
    st.header("Chat with the generated agent")
    st.caption(
        "Try a question covered by the source documents, then check its answer and citations."
    )
    st.caption(
        "Each question is capped at five hosted model calls. A citation or provider failure is shown as an explanation; it does not silently bypass source checks."
    )
    if "playground_messages" not in st.session_state:
        st.session_state.playground_messages = []
    if st.session_state.get("playground_run") != str(run):
        st.session_state.playground_messages = []
        st.session_state.playground_run = str(run)
    for message in st.session_state.playground_messages:
        with st.chat_message(message["role"]):
            if message.get("error"):
                st.warning(message["content"])
            else:
                st.markdown(message["content"])
            if message.get("details"):
                with st.expander("Sources and response details"):
                    st.json(message["details"])
    question = st.chat_input("Ask a question grounded in this run's documents")
    if question and question.strip():
        st.session_state.playground_messages.append(
            {"role": "user", "content": question}
        )
        try:
            with st.spinner(
                "Searching the local knowledge base and asking the hosted model…"
            ):
                agent, index = load(agent_file)
            result = respond(
                agent,
                index,
                Provider(agent.model, calls=5, tokens=12000, seconds=300),
                question,
            )
            answer = result["answer"]["text"]
            st.session_state.playground_messages.append(
                {"role": "assistant", "content": answer, "details": result}
            )
            with st.chat_message("assistant"):
                st.markdown(answer)
                with st.expander("Sources and response details"):
                    st.json(result)
        except Exception as exc:
            if isinstance(exc, ValueError) and str(exc) == "unsupported output":
                explanation = "The model replied without a valid source citation. ForgeAI withheld the answer to avoid presenting an unsupported claim. Try asking for a specific fact that appears in the uploaded catalogue, or retry the same question."
            elif "rate limit" in str(exc).lower() or "budget" in str(exc).lower():
                explanation = "The hosted model request was stopped by the provider quota or this run's request budget. Wait for the quota to reset, then try again."
            else:
                explanation = f"The request failed: {exc}. Check the provider key, model availability, or local connection, then retry."
            st.session_state.playground_messages.append(
                {
                    "role": "assistant",
                    "content": explanation,
                    "error": True,
                }
            )
            st.warning(explanation)
    if st.session_state.playground_messages and st.button("Clear conversation"):
        st.session_state.playground_messages = []
        st.rerun()
else:
    st.header("Quality report")
    st.caption(
        "A review summary of development and held-out performance for the selected run."
    )
    card = data("scorecard.json")
    if card.get("status") == "incomplete":
        st.warning(
            "This run stopped before all evaluation cases were completed. Observed results are partial."
        )
        st.markdown((run / "quality_report.md").read_text())
        st.json(card)
        st.stop()
    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Development",
        f"{card['selected_pass']} / {card['development_total']}",
        f"{card['selected_pass'] / max(1, card['development_total']):.0%}",
    )
    c2.metric(
        "Held out",
        f"{card['holdout_pass']} / {card['holdout_total']}",
        f"{card['holdout_pass'] / max(1, card['holdout_total']):.0%}",
    )
    c3.metric("Unresolved failures", len(card.get("failures", [])))
    st.markdown("### Score comparison")
    score_counts = card.get("candidate_pass_counts", [])
    if score_counts:
        st.bar_chart(
            {"Passed development cases": score_counts},
            x_label="Baseline and optimization pass",
            y_label="Passed cases",
        )
    st.markdown((run / "quality_report.md").read_text())
    st.divider()
    st.markdown("### Export review bundle")
    st.caption(
        "The ZIP includes the manifest, source snapshot, evaluation traces, scorecard, and final agent definition."
    )
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for f in run.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(run))
    st.download_button("Download run", archive.getvalue(), run.name + ".zip")
