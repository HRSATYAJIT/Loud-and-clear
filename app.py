"""
Loud and Clear — anonymous head-office survey.

Streamlit front end, Google Sheets as the store. Nothing identifying is
collected or written: no name, no email, no employee id, no IP address,
no submission time beyond the date.
"""

import datetime as dt
import json
import random

import streamlit as st

# ---------------------------------------------------------------- config

CYCLE = "2026-12"
SHEET_NAME = "Loud and Clear responses"

DEPARTMENTS = [
    "Sales and Growth",
    "Kiosk",
    "Finance",
    "HR",
    "Operations",
    "Production | Procurement",
    "Marketing and Design",
    "NPD | Quality",
    "Others",
]
TENURE = [
    "Less than 1 year",
    "1\u20133 years",
    "3\u20135 years",
    "5+ years",
]
GENDER = ["Male", "Female", "Prefer not to say"]
LOCATION = ["Bangalore HQ", "Factory", "Field Sales"]

# Four points, no midpoint — matching last year's scale exactly. Adding a
# neutral option would shift every distribution and break the trend.
AGREE = [
    "Strongly Disagree",
    "Disagree",
    "Agree",
    "Strongly Agree",
]

# (id, theme, type, text)
# "carried" items are worded exactly as in the 2025 survey. Do not reword
# them: the whole point of this instrument is year-on-year comparability.
QUESTIONS = [
    ("enps", "The one question", "nps",
     "On a scale of 0\u201310, how likely are you to recommend GO DESi as a "
     "great place to work to your friends or family?"),

    ("c1", "Direction and clarity", "agree",
     "I clearly understand how my daily targets contribute to GO DESi's overall business growth."),
    ("c2", "Direction and clarity", "agree",
     "Changes in company strategy or product direction are communicated to my team clearly and on time."),
    ("c3", "Direction and clarity", "agree",
     "I take pride in the quality of GO DESi products we manufacture and sell."),
    ("c4", "Direction and clarity", "agree",
     "My daily responsibilities and KPIs are clearly defined."),

    ("e1", "Tools and ways of working", "agree",
     "I am provided with the tools and technology needed to hit my targets efficiently."),
    ("e2", "Tools and ways of working", "agree",
     "Internal processes help me move faster rather than create bottlenecks."),
    ("e3", "Tools and ways of working", "agree",
     "Different departments collaborate well to solve problems."),
    ("e4", "Tools and ways of working", "agree",
     "The operational pace allows a sustainable work-life balance."),

    ("l1", "Manager and leadership", "agree",
     "My direct supervisor provides actionable feedback that helps me perform better."),
    ("l2", "Manager and leadership", "agree",
     "Hard work and hitting targets are recognized by leadership."),
    ("l3", "Manager and leadership", "agree",
     "My supervisor treats me with respect and cares about my well-being."),
    ("l4", "Manager and leadership", "agree",
     "I am trusted to make decisions to solve problems in my day-to-day work."),
    ("l5", "Manager and leadership", "agree",
     "I feel safe reporting problems or mistakes without fear of retaliation."),

    ("g1", "Growth and reward", "agree",
     "I see a clear path for career growth and earning potential at GO DESi."),
    ("g2", "Growth and reward", "agree",
     "I get opportunities to learn new skills relevant to my role."),

    # --- NEW IN 2026 (no 2025 baseline) ---
    ("n1", "Growth and reward", "agree",
     "I understand how my pay is determined."),
    ("n2", "Growth and reward", "agree",
     "Compared with people doing similar work here, I believe I am paid fairly."),
    ("n3", "Growth and reward", "agree",
     "I can see myself working at GO DESi two years from now."),

    ("keep", "In your own words", "text",
     "What is the ONE thing GO DESi should protect and NEVER change?"),
    ("fix", "In your own words", "text",
     "What is the one bottleneck or recurring problem we must fix immediately?"),
]

# Items with a 2025 baseline, for the year-on-year comparison.
CARRIED = {"enps", "c1", "c2", "c3", "c4", "e1", "e2", "e3", "e4",
           "l1", "l2", "l3", "l4", "l5", "g1", "g2", "keep", "fix"}

TEXT_IDS = [q[0] for q in QUESTIONS if q[2] == "text"]
ITEM_IDS = [q[0] for q in QUESTIONS if q[2] == "agree"]
DEMOGRAPHICS = ["department", "tenure", "location", "gender"]
TOTAL = len(QUESTIONS) + len(DEMOGRAPHICS)  # 2025 counted these as questions too

st.set_page_config(
    page_title="Loud and Clear",
    page_icon="◆",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------- styling

st.markdown(
    """<style>
  @import url('https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');
  :root{--bg:#FBF8F4; --surface:#FFFFFF; --fg:#1C1815; --muted:#6E655C; --line:#E4DCD2; --accent:#E0531C; --accent-soft:#FBEADF}
  .stApp{background:var(--bg)}
  header[data-testid="stHeader"]{background:transparent}
  [data-testid="stDecoration"]{display:none}
  [data-testid="stToolbar"]{display:none}
  #MainMenu, footer{visibility:hidden}
  .block-container{max-width:680px; padding-top:2.2rem; padding-bottom:4rem}
  html, body, [class*="css"]{font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; color:var(--fg)}
  h1,h2,h3{font-family:'Archivo','Helvetica Neue',Arial,sans-serif !important}
  h1{font-weight:700 !important; font-size:2rem !important; letter-spacing:-.02em; line-height:1.15 !important; text-wrap:balance}
  h2{font-weight:600 !important; font-size:1.35rem !important; letter-spacing:-.01em; line-height:1.3 !important; text-wrap:balance; margin-bottom:1.2rem !important}
  .rail{display:flex; align-items:center; gap:14px; margin-bottom:2rem}
  .brandmark{display:flex; align-items:center; gap:8px; font-family:'Archivo',sans-serif; font-weight:700; font-size:.72rem; letter-spacing:.14em; text-transform:uppercase; color:var(--muted); white-space:nowrap}
  .brandmark .dot{width:9px; height:9px; border-radius:50%; background:var(--accent)}
  .bar{flex:1; height:4px; background:var(--line); border-radius:99px; overflow:hidden; min-width:0}
  .bar span{display:block; height:100%; background:var(--accent); transition:width .3s ease}
  .count{font-size:.76rem; color:var(--muted); font-variant-numeric:tabular-nums; white-space:nowrap; text-align:right}
  .eyebrow{font-family:'Archivo',sans-serif; font-size:.68rem; font-weight:600; letter-spacing:.16em; text-transform:uppercase; color:var(--accent); margin-bottom:.5rem}
  .theme-tag{display:inline-block; font-family:'Archivo',sans-serif; font-size:.66rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); border:1px solid var(--line); border-radius:99px; padding:4px 11px; margin-bottom:1rem}
  .muted{color:var(--muted); font-size:.95rem; line-height:1.55}
  .lead{font-size:1.05rem; color:var(--fg); margin-bottom:1.2rem}
  .promise{background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:18px 20px; margin:1.4rem 0}
  .promise div{display:flex; gap:11px; align-items:flex-start; font-size:.92rem; color:var(--muted); line-height:1.5; margin-bottom:10px}
  .promise div:last-child{margin-bottom:0}
  .promise .tick{flex:none; width:19px; height:19px; border-radius:50%; background:var(--accent-soft); color:var(--accent); display:grid; place-items:center; font-size:11px; font-weight:700}
  .stButton > button{width:100%; text-align:left !important; justify-content:flex-start !important; background:var(--surface); color:var(--fg); border:1px solid var(--line); border-radius:11px; padding:.85rem 1.05rem; font-weight:400; font-size:1rem; transition:border-color .14s, background .14s}
  .stButton > button:hover{border-color:var(--accent); background:var(--surface); color:var(--fg)}
  .stButton > button:focus:not(:active){border-color:var(--accent); color:var(--fg)}
  .stButton > button[kind="primary"]{background:var(--accent-soft); border-color:var(--accent); color:var(--fg); text-align:left !important; justify-content:flex-start !important; font-weight:500}
  .stButton > button[kind="primary"]:hover{background:var(--accent-soft); border-color:var(--accent); color:var(--fg)}
  [data-testid="stColumn"] .stButton > button[kind="primary"]{background:var(--accent); border-color:var(--accent); color:#fff; text-align:center !important; justify-content:center !important; font-weight:600}
  [data-testid="stColumn"] .stButton > button[kind="primary"]:hover{background:var(--accent); opacity:.9; color:#fff}
  .stButton > button[kind="tertiary"]{background:none; border:none; color:var(--muted); text-align:center; justify-content:center; font-size:.9rem}
  .stButton > button[kind="tertiary"]:hover{color:var(--fg)}
  .stButton > button:disabled, .stButton > button[kind="primary"]:disabled{background:var(--line); border-color:var(--line); color:var(--muted); opacity:1; cursor:not-allowed}
  .stButton > button:disabled:hover{background:var(--line); border-color:var(--line); color:var(--muted)}
  .stTextArea textarea{background:var(--surface); border:1px solid var(--line); border-radius:12px; font-size:1rem; line-height:1.6; color:var(--fg); min-height:170px}
  hr{border-color:var(--line); margin:1.6rem 0 1.2rem}
  .seal{width:60px; height:60px; border-radius:50%; background:var(--accent-soft); color:var(--accent); display:grid; place-items:center; margin:1.5rem auto 1.4rem; font-size:26px}
  [data-testid="stColumn"] .stButton > button{text-align:center !important; justify-content:center !important}
  [data-testid="stColumn"] .stButton > button{padding-left:0; padding-right:0}
  .stButton > button{min-height:48px}
  .stButton, [data-testid="stButton"]{width:100%}
  [data-testid="stElementContainer"]:has(> [data-testid="stButton"]){width:100%}
  .stButton > button{width:100%}
  .stButton > button > div, .stButton > button p{width:100%; text-align:left !important; justify-content:flex-start !important; margin:0}
  [data-testid="stColumn"] .stButton > button > div, [data-testid="stColumn"] .stButton > button p{text-align:center !important; justify-content:center !important}
  @media (max-width:640px){
    .block-container{padding-top:1.2rem; padding-bottom:3rem; padding-left:1rem; padding-right:1rem}
    h1{font-size:1.6rem !important}
    h2{font-size:1.15rem !important; margin-bottom:1rem !important}
    .stButton > button{font-size:.95rem; padding:.8rem .9rem; min-height:52px}
    [data-testid="stColumn"] .stButton > button{font-size:1rem; min-height:46px}
    .rail{gap:9px; margin-bottom:1.4rem}
    .brandmark{font-size:.6rem; letter-spacing:.1em}
    .count{font-size:.68rem}
    .promise{padding:14px 15px}
    .promise div{font-size:.88rem}
    .lead{font-size:1rem}
    .stTextArea textarea{min-height:140px; font-size:16px}
    [data-testid="stColumn"]{min-width:0 !important}
    [data-testid="stHorizontalBlock"]{flex-wrap:nowrap}
  }
  [data-testid="stHorizontalBlock"]{gap:.4rem}
</style>""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- state

if "step" not in st.session_state:
    st.session_state.step = -1          # -1 intro, 0 about you, 1..N questions, N+1 review, N+2 done
if "answers" not in st.session_state:
    st.session_state.answers = {}

A = st.session_state.answers


def answered() -> int:
    n = sum(1 for k in DEMOGRAPHICS if A.get(k))
    # Gender is optional, as it was in 2025: count it once the respondent has
    # moved past the about-you step, so skipping it never reads as incomplete.
    if not A.get("gender") and st.session_state.step > 0:
        n += 1
    n += sum(1 for q in QUESTIONS if q[2] != "text" and A.get(q[0]) is not None)
    # The free-text questions are optional, so each counts as done once
    # answered or once the respondent has moved past it.
    for pos, tid in enumerate(TEXT_IDS):
        step_of = [q[0] for q in QUESTIONS].index(tid) + 1
        if A.get(tid, "").strip() or st.session_state.step > step_of:
            n += 1
    return n


def go(step: int):
    st.session_state.step = step
    st.rerun()


def rail(show_count: bool = True):
    done = answered()
    pct = round(done / TOTAL * 100)
    count = f"{done} / {TOTAL}" if show_count else ""
    st.markdown(
        f'<div class="rail">'
        f'<div class="brandmark"><span class="dot"></span>Loud and Clear</div>'
        f'<div class="bar"><span style="width:{pct}%"></span></div>'
        f'<div class="count">{count}</div></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------- storage

@st.cache_resource(show_spinner=False)
def _worksheet():
    """Open the response sheet. Cached so we authenticate once per container."""
    import gspread
    from google.oauth2.service_account import Credentials

    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    client = gspread.authorize(creds)
    sheet = client.open_by_key(st.secrets["sheet_id"])
    try:
        ws = sheet.worksheet("responses")
    except Exception:
        ws = sheet.add_worksheet(title="responses", rows=1000, cols=30)

    header = ["submitted_on", "cycle", "department", "tenure", "location",
              "gender", "enps"] + ITEM_IDS + TEXT_IDS
    if ws.row_values(1) != header:
        # gspread 6 takes values first; keywords keep this unambiguous.
        ws.update(values=[header], range_name="A1")
    return ws


def save() -> bool:
    """Append one row. Returns False on failure; the caller must not block the
    respondent either way."""
    row = [
        dt.date.today().isoformat(),   # date only: a timestamp plus a small
        CYCLE,                         # department is itself a weak identifier
        A.get("department", ""),
        A.get("tenure", ""),
        A.get("location", ""),
        A.get("gender", ""),
        A.get("enps", ""),
        *[A.get(i, "") for i in ITEM_IDS],
        *[(A.get(t) or "").strip()[:4000] for t in TEXT_IDS],
    ]
    try:
        _worksheet().append_row(row, value_input_option="RAW")
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- screens

def screen_intro():
    rail(show_count=False)
    st.markdown("# Loud and Clear")
    st.markdown('<p class="lead">25 questions. About 4 minutes. Completely anonymous.</p>',
                unsafe_allow_html=True)
    st.markdown(
        '<div class="promise">'
        '<div><span class="tick">✓</span><span>No name, no email, no employee ID, no IP address.</span></div>'
        '<div><span class="tick">✓</span><span>Only gender, department and time at GO DESi.</span></div>'
        '<div><span class="tick">✓</span><span>Nothing reported below 5 responses.</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    if st.button("Start", type="primary", key="start"):
        go(0)


def screen_about():
    rail()
    st.markdown('<span class="theme-tag">About you</span>', unsafe_allow_html=True)
    st.markdown("## Four questions, so we can see where experience differs.")

    # Same four, in the same order, as the 2025 survey.
    for key, label, options in (
        ("department", "Which department do you work in?", DEPARTMENTS),
        ("tenure", "How long have you been with GO DESi?", TENURE),
        ("location", "Where are you primarily based?", LOCATION),
        ("gender", "Gender (Optional)", GENDER),
    ):
        st.markdown(f'<p class="eyebrow">{label}</p>', unsafe_allow_html=True)
        for opt in options:
            chosen = A.get(key) == opt
            if st.button(
                ("● " if chosen else "○ ") + opt,
                key=f"{key}_{opt}",
                type="secondary",
            ):
                A[key] = opt
                st.rerun()
        st.markdown("<div style='height:.9rem'></div>", unsafe_allow_html=True)

    st.markdown("---")
    c1, c2 = st.columns([1, 2])
    with c1:
        if st.button("Back", key="about_back", type="tertiary"):
            go(-1)
    with c2:
        ready = all(A.get(k) for k in ("department", "tenure", "location"))
        if st.button("Continue", type="primary", disabled=not ready, key="about_next"):
            go(1)


def screen_question(idx: int):
    qid, theme, kind, text = QUESTIONS[idx - 1]
    rail()
    st.markdown(f'<span class="theme-tag">{theme}</span>', unsafe_allow_html=True)
    st.markdown(f"## {text}")

    if kind == "nps":
        st.markdown(
            '<div style="display:flex;justify-content:space-between;'
            'font-size:.78rem;color:var(--muted);margin-bottom:.5rem">'
            '<span>0 — Not at all likely</span><span>10 — Extremely likely</span></div>',
            unsafe_allow_html=True,
        )
        for row_start in (0, 6):
            cols = st.columns(6 if row_start == 0 else 5)
            for n, col in zip(range(row_start, min(row_start + 6, 11)), cols):
                with col:
                    if st.button(
                        str(n),
                        key=f"nps_{n}",
                        type="primary" if A.get(qid) == n else "secondary",
                    ):
                        A[qid] = n
                        st.rerun()

    elif kind == "agree":
        for i, label in enumerate(AGREE, start=1):
            chosen = A.get(qid) == i
            if st.button(
                ("● " if chosen else "○ ") + label,
                key=f"{qid}_{i}",
                type="primary" if chosen else "secondary",
            ):
                A[qid] = i
                st.rerun()

    else:  # free text
        st.markdown(
            '<p class="muted">Optional, and the answer we read most closely. '
            "Please don't include names.</p>",
            unsafe_allow_html=True,
        )
        A[qid] = st.text_area(
            "Your answer",
            value=A.get(qid, ""),
            placeholder="In a sentence or two…",
            label_visibility="collapsed",
            key=f"text_{qid}",
        )

    st.markdown("---")
    c1, c2 = st.columns([1, 2])
    with c1:
        if st.button("Back", key=f"back_{qid}", type="tertiary"):
            go(idx - 1)
    with c2:
        if kind == "text":
            # Only the LAST question goes to review; the first free-text
            # question must still advance to the second one.
            last = idx == len(QUESTIONS)
            label = "Review and submit" if last else "Next"
            if st.button(label, type="primary", key=f"to_next_{qid}"):
                go(idx + 1)
        else:
            waiting = A.get(qid) is None
            if st.button("Next", type="primary",
                         disabled=waiting, key=f"next_{qid}"):
                go(idx + 1)
            if waiting:
                st.markdown(
                    '<p class="muted" style="margin-top:.5rem">'
                    "Choose an option above, then press Next.</p>",
                    unsafe_allow_html=True,
                )


def screen_review():
    rail()
    skipped = [(i, q) for i, q in enumerate(QUESTIONS, start=1)
               if q[2] != "text" and A.get(q[0]) is None]

    st.markdown('<span class="theme-tag">Last step</span>', unsafe_allow_html=True)
    if skipped:
        st.markdown(f"## You have {len(skipped)} question"
                    f"{'s' if len(skipped) > 1 else ''} left.")
        st.markdown('<p class="muted">You can submit as is. Tap one to go back to it.</p>',
                    unsafe_allow_html=True)
        for i, q in skipped[:6]:
            if st.button(q[3], key=f"skip_{q[0]}", type="secondary"):
                go(i)
    else:
        st.markdown("## That's everything. Ready to submit?")
        st.markdown(
            '<p class="muted">Once submitted, answers can\'t be traced back to you — '
            "which also means they can't be edited or withdrawn.</p>",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    c1, c2 = st.columns([1, 2])
    with c1:
        if st.button("Back", key="review_back", type="tertiary"):
            go(len(QUESTIONS))
    with c2:
        if st.button("Submit anonymously", type="primary", key="submit"):
            with st.spinner("Submitting…"):
                st.session_state.saved = save()
            st.session_state.answers = {}
            go(len(QUESTIONS) + 2)


def screen_done():
    rail(show_count=False)
    st.markdown('<div class="seal">✓</div>', unsafe_allow_html=True)
    st.markdown("# Heard. Thank you.")
    st.markdown('<p class="lead">Nothing identifying was recorded with it.</p>',
                unsafe_allow_html=True)
    if st.session_state.get("saved") is False:
        st.markdown(
            '<p class="muted">We hit a problem saving this one. Please tell People '
            "& Culture that the survey showed a save error, without saying what you "
            "answered.</p>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<p class="muted">We\'ll come back to everyone with what the results '
            "said and what we're doing about it.</p>",
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------- router

step = st.session_state.step
if step == -1:
    screen_intro()
elif step == 0:
    screen_about()
elif step <= len(QUESTIONS):
    screen_question(step)
elif step == len(QUESTIONS) + 1:
    screen_review()
else:
    screen_done()
