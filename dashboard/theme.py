"""
Design tokens, page CSS and the Plotly template shared by every page.

Colour roles
  - Brand accent (teal/cyan) marks the MODEL everywhere: forecast lines, forecast ranges, KPI accents.
  - Reported cases are drawn in the primary ink (near-white), baselines in greys (emphasis, not hue).
  - Alert levels use a reserved status palette (red / amber / blue) that passes colour-blind checks
    on the navy surface and is always shown with a text label, never colour alone.
  - Rainfall uses one blue hue, magnitude uses a single-hue teal ramp.
"""

import plotly.graph_objects as go
import plotly.io as pio

# ----------------------------------------------------------------- surfaces & ink
PAGE = "#060B16"
SURFACE = "#0B1324"          # cards
SURFACE_2 = "#0E1729"        # raised elements / chart surface
LINE = "#1C2A44"             # hairline borders
GRID = "#16223A"             # chart gridlines
AXIS = "#2A3A5A"
INK = "#E6EDF7"
INK_2 = "#A7B4CC"            # secondary text, axis ticks
INK_3 = "#6F7F9C"            # tertiary text

# ----------------------------------------------------------------- data colours
ACCENT = "#2DD4BF"           # teal: the model
ACCENT_2 = "#22D3EE"         # cyan: highlights
ACCENT_SOFT = "rgba(45,212,191,0.18)"
ACCENT_SOFT_2 = "rgba(45,212,191,0.08)"
ACTUAL = INK
BASELINE = ["#8090AB", "#5D6C88", "#3F4C66"]     # naive, 4-week mean, last year
CHANNEL = "#8B9BB8"
CHANNEL_SOFT = "rgba(139,155,184,0.14)"
RAIN = "#3B8FE8"
TEAL_RAMP = ["#0B1324", "#0D3A44", "#0F5F63", "#14857F", "#25AA97", "#56CDB0", "#A7EFD8"]

ALERT = {
    "High":     {"color": "#EF5A5B", "soft": "rgba(239,90,91,0.14)", "text": "#FCA5A5", "icon": "▲", "order": 0},
    "Elevated": {"color": "#F5A524", "soft": "rgba(245,165,36,0.14)", "text": "#FCD34D", "icon": "◆", "order": 1},
    "Normal":   {"color": "#3B82F6", "soft": "rgba(59,130,246,0.14)", "text": "#93C5FD", "icon": "●", "order": 2},
    "Unknown":  {"color": "#64748B", "soft": "rgba(100,116,139,0.18)", "text": "#CBD5E1", "icon": "○", "order": 3},
}
ALERT_ORDER = ["High", "Elevated", "Normal", "Unknown"]

FONT = "Inter, 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif"
MONO = "ui-monospace, 'SFMono-Regular', 'Cascadia Mono', 'JetBrains Mono', Menlo, Consolas, monospace"

# ----------------------------------------------------------------- plotly template
pio.templates["surveillance"] = go.layout.Template(
    layout=dict(
        font=dict(family=FONT, color=INK, size=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=[ACCENT, *BASELINE, RAIN],
        hoverlabel=dict(bgcolor=SURFACE_2, bordercolor=AXIS, font=dict(family=FONT, color=INK, size=12)),
        xaxis=dict(showgrid=False, linecolor=AXIS, ticks="outside", tickcolor=AXIS, ticklen=4,
                   tickfont=dict(color=INK_2), title=dict(font=dict(color=INK_2, size=12)), zeroline=False),
        yaxis=dict(gridcolor=GRID, gridwidth=1, linecolor="rgba(0,0,0,0)", zeroline=False,
                   tickfont=dict(color=INK_2), title=dict(font=dict(color=INK_2, size=12))),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, bgcolor="rgba(0,0,0,0)",
                    font=dict(color=INK_2, size=12), title=None),
        margin=dict(l=8, r=8, t=36, b=8),
        hovermode="closest",
    )
)
pio.templates.default = "plotly_dark+surveillance"

PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}


def style(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(height=height, showlegend=legend,
                      margin=dict(l=8, r=8, t=36 if legend else 12, b=8))
    return fig


# ----------------------------------------------------------------- page CSS
CSS = f"""
<style>
:root {{ --accent: {ACCENT}; --ink: {INK}; --ink2: {INK_2}; --ink3: {INK_3}; --line: {LINE};
         --surface: {SURFACE}; --surface2: {SURFACE_2}; }}
html, body, .stApp, .stMarkdown, button, input, textarea, select,
[data-testid="stWidgetLabel"] {{ font-family: {FONT} !important; }}
.stApp {{ background:
    radial-gradient(1100px 520px at 100% -10%, rgba(34,211,238,.08), transparent 60%),
    radial-gradient(900px 480px at -10% 0%, rgba(45,212,191,.06), transparent 60%), {PAGE}; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1360px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
h1, h2, h3 {{ letter-spacing: -.02em; }}

/* sidebar */
section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #08101F 0%, #060B16 100%);
    border-right: 1px solid {LINE}; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a {{ border-radius: 10px; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {{
    background: rgba(45,212,191,.12); }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: {ACCENT} !important; }}
[data-testid="stSidebarLogo"], [data-testid="stLogo"] {{ height: 2.6rem !important; max-width: 100%; }}
.brand {{ display:flex; gap:10px; align-items:center; padding: 2px 2px 14px; }}
.brand .mark {{ width:34px; height:34px; border-radius:10px; display:grid; place-items:center;
    background: linear-gradient(135deg, {ACCENT} 0%, #0EA5E9 100%); color:#04121A; font-weight:900; font-size:15px; }}
.brand .name {{ font-weight:800; color:{INK}; line-height:1.1; font-size:.98rem; }}
.brand .sub {{ color:{INK_3}; font-size:.74rem; letter-spacing:.06em; text-transform:uppercase; }}
.side-meta {{ border:1px solid {LINE}; border-radius:12px; padding:10px 12px; font-size:.78rem; color:{INK_2};
    background: rgba(255,255,255,.02); line-height:1.55; }}
.side-meta b {{ color:{INK}; font-weight:600; }}

/* page header */
.page-head {{ margin: 0 0 18px; }}
.eyebrow {{ font-size:.72rem; letter-spacing:.16em; text-transform:uppercase; color:{ACCENT}; font-weight:700; }}
.page-head h1 {{ font-size:1.9rem; font-weight:800; color:{INK}; margin:4px 0 6px; padding:0; }}
.page-head p {{ color:{INK_2}; margin:0; max-width: 820px; font-size:.96rem; line-height:1.55; }}

/* cards */
div[data-testid="stVerticalBlockBorderWrapper"] {{ background: linear-gradient(180deg, {SURFACE} 0%, #0A1120 100%);
    border-radius: 16px !important; border-color: {LINE} !important; }}
.card-title {{ font-weight:700; color:{INK}; font-size:1rem; margin-bottom:2px; }}
.card-sub {{ color:{INK_2}; font-size:.82rem; margin-bottom:8px; line-height:1.45; }}

/* KPI tiles */
.kpis {{ display:grid; grid-template-columns: repeat(var(--n,4), minmax(0,1fr)); gap:12px; margin: 4px 0 16px; }}
.kpi {{ background: linear-gradient(180deg, {SURFACE_2} 0%, {SURFACE} 100%); border:1px solid {LINE};
    border-radius:14px; padding:14px 16px; position:relative; overflow:hidden; }}
.kpi::before {{ content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background: var(--kc, {ACCENT}); opacity:.9; }}
.kpi .label {{ color:{INK_2}; font-size:.76rem; font-weight:600; letter-spacing:.01em; }}
.kpi .value {{ font-size:1.7rem; font-weight:800; letter-spacing:-.02em; margin-top:2px; color:{INK}; }}
.kpi .value small {{ font-size:.85rem; color:{INK_2}; font-weight:600; margin-left:4px; }}
.kpi .sub {{ color:{INK_3}; font-size:.76rem; margin-top:2px; }}
.kpi .sub.good {{ color:{ACCENT}; font-weight:600; }}
@media (max-width: 900px) {{ .kpis {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
    .page-head h1 {{ font-size:1.45rem; }} .block-container {{ padding-top: 3.6rem; }} }}

/* banners */
.banner {{ border-radius:12px; padding:11px 14px; font-size:.9rem; margin: 0 0 14px; border:1px solid;
    display:flex; gap:10px; align-items:flex-start; line-height:1.5; }}
.banner .ic {{ font-weight:800; }}

/* badges */
.badge {{ display:inline-flex; gap:5px; align-items:center; padding:2px 9px; border-radius:999px;
    font-size:.72rem; font-weight:700; border:1px solid; white-space:nowrap; }}

/* district risk list */
.dlist {{ max-height: 560px; overflow-y:auto; padding-right:4px; }}
.drow {{ display:grid; grid-template-columns: 1fr auto; gap:4px 10px; padding:10px 12px; border:1px solid {LINE};
    border-left:3px solid; border-radius:12px; margin-bottom:8px; background: rgba(255,255,255,.015); }}
.drow .n {{ font-weight:700; color:{INK}; font-size:.92rem; }}
.drow .v {{ font-weight:800; color:{INK}; font-size:1.15rem; text-align:right; }}
.drow .m {{ color:{INK_3}; font-size:.75rem; }}
.meter {{ grid-column: 1 / -1; height:5px; background:{GRID}; border-radius:999px; position:relative; overflow:hidden; }}
.meter > span {{ position:absolute; left:0; top:0; bottom:0; border-radius:999px; }}
.meter > i {{ position:absolute; top:-2px; bottom:-2px; width:2px; background:{INK_2}; left:50%; }}
.dlist::-webkit-scrollbar {{ width:8px; }} .dlist::-webkit-scrollbar-thumb {{ background:{LINE}; border-radius:8px; }}

/* tables */
[data-testid="stDataFrame"] {{ border:1px solid {LINE}; border-radius:12px; }}

/* widgets */
[data-testid="stSegmentedControl"] button[aria-checked="true"], div[data-baseweb="button-group"] button[kind$="Active"] {{
    background: rgba(45,212,191,.16) !important; border-color: {ACCENT} !important; color: {ACCENT} !important; }}
[data-testid="stExpander"] details {{ border-color:{LINE} !important; border-radius:12px !important; background:{SURFACE}; }}

.note {{ color:{INK_3}; font-size:.8rem; line-height:1.5; }}
.footer {{ color:{INK_3}; font-size:.78rem; text-align:center; margin-top: 34px; padding-top:14px;
    border-top:1px solid {LINE}; }}
.footer a {{ color:{INK_2}; }}

/* ---------- command-centre layer for every page ---------- */
/* sections instead of cards: bordered containers become open blocks under a hairline heading */
div[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMain"] [data-testid="stVerticalBlock"]:not([class*="st-key-"]) {{ background: transparent !important;
    border: none !important; border-radius: 0 !important; padding: 0 !important; box-shadow: none !important; }}
.page-head {{ margin: 0 0 22px; }}
.cc-h1 {{ font-size:2.35rem !important; line-height:1.05 !important; font-weight:800 !important;
    letter-spacing:-.035em !important; color:{INK} !important; margin:8px 0 10px !important; padding:0 !important; }}
[data-testid="stElementContainer"]:has(.cc-sec) {{ margin-top:14px; }}
.cc-kpis .v small {{ margin-left:4px; font-size:.78rem; font-weight:500; color:{INK_3}; }}
.cc-secsub {{ color:{INK_3}; font-size:.82rem; line-height:1.5; margin:6px 0 10px; }}
.cc-strip.cc-kpis {{ grid-template-columns: repeat(var(--n,4), minmax(0,1fr)); margin: 0 0 26px; }}
.cc-kpis > div {{ position:relative; }}
.cc-kpis > div::before {{ content:""; position:absolute; top:-1px; left:0; width:28px; height:2px;
    background: var(--kc, {ACCENT}); }}
.cc-kpis > div + div::before {{ left:18px; }}
.banner {{ border-radius:0 !important; border-width:0 0 0 2px !important; background: rgba(255,255,255,.015) !important;
    padding:9px 14px !important; font-size:.86rem; }}
[data-testid="stDataFrame"] {{ border-radius:0 !important; border-left:none !important; border-right:none !important; }}
[data-testid="stExpander"] details {{ border-radius:0 !important; background: transparent !important;
    border-left:none !important; border-right:none !important; }}
section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {{ font-family:{MONO}; font-size:.64rem;
    letter-spacing:.16em; text-transform:uppercase; color:{INK_3}; }}
.cc-board.scroll .cc-row {{ grid-template-columns:14px minmax(0,1fr) 56px 40px; gap:8px; }}
.cc-board.scroll {{ max-height: 690px; overflow-y:auto; padding-right:6px; }}
.cc-board.scroll::-webkit-scrollbar {{ width:6px; }} .cc-board.scroll::-webkit-scrollbar-thumb {{ background:{LINE}; }}

/* ---------- command-centre homepage (cc-*) ---------- */
.cc-status {{ display:flex; flex-wrap:wrap; justify-content:space-between; gap:6px 18px; font-family:{MONO};
    font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:{INK_3};
    border-top:1px solid {LINE}; border-bottom:1px solid {LINE}; padding:7px 0; margin:-6px 0 26px; }}
.cc-status span {{ white-space:nowrap; }} .cc-status b {{ color:{INK_2}; font-weight:600; }}
.cc-live {{ display:inline-block; width:7px; height:7px; border-radius:50%; background:{ACCENT}; margin-right:7px;
    box-shadow:0 0 0 0 rgba(45,212,191,.6); animation:ccpulse 2.4s infinite; vertical-align:1px; }}
@keyframes ccpulse {{ 0% {{ box-shadow:0 0 0 0 rgba(45,212,191,.55); }} 70% {{ box-shadow:0 0 0 8px rgba(45,212,191,0); }}
    100% {{ box-shadow:0 0 0 0 rgba(45,212,191,0); }} }}
.cc-stale {{ color:{ALERT['Elevated']['text']}; }} .cc-stale b {{ color:{ALERT['Elevated']['text']}; }}
.cc-eyebrow {{ font-family:{MONO}; font-size:.7rem; letter-spacing:.18em; text-transform:uppercase; color:{ACCENT}; }}
.cc-title {{ font-size:2.75rem; line-height:1.02; font-weight:800; letter-spacing:-.035em; color:{INK};
    margin:8px 0 10px; }}
.cc-title em {{ font-style:normal; color:{INK_3}; font-weight:700; }}
.cc-lede {{ color:{INK_2}; font-size:.95rem; line-height:1.55; max-width:620px; margin:0 0 18px; }}
.cc-maplabel {{ display:flex; justify-content:space-between; align-items:baseline; font-family:{MONO};
    font-size:.68rem; letter-spacing:.12em; text-transform:uppercase; color:{INK_3}; margin:4px 0 8px; }}
.cc-maplabel b {{ color:{INK}; font-weight:600; }}
.st-key-cc_map {{ border:1px solid {LINE}; border-radius:14px; overflow:hidden; background:#05090F;
    box-shadow: 0 0 0 1px rgba(34,211,238,.04), 0 30px 80px -40px rgba(34,211,238,.25); }}
.st-key-cc_map [data-testid="stPlotlyChart"] {{ margin:0; }}
.cc-legend {{ display:flex; flex-wrap:wrap; gap:6px 18px; font-size:.78rem; color:{INK_2}; margin:10px 2px 0; }}
.cc-legend i {{ display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:6px; vertical-align:0; }}
.cc-legend .k {{ color:{INK_3}; }}
.cc-side {{ padding-left:6px; }}
.cc-big {{ display:flex; align-items:flex-end; gap:14px; margin:6px 0 4px; }}
.cc-big .num {{ font-size:5.2rem; line-height:.82; font-weight:800; letter-spacing:-.05em;
    font-variant-numeric:tabular-nums; }}
.cc-big .txt {{ color:{INK}; font-size:1.05rem; font-weight:600; line-height:1.3; padding-bottom:4px; }}
.cc-big .txt small {{ display:block; color:{INK_3}; font-weight:500; font-size:.8rem; }}
.cc-reads {{ display:grid; grid-template-columns:1fr 1fr; gap:0 22px; margin:18px 0 22px; }}
.cc-read {{ border-top:1px solid {LINE}; padding:10px 0 12px; }}
.cc-read .l {{ font-family:{MONO}; font-size:.62rem; letter-spacing:.12em; text-transform:uppercase; color:{INK_3}; }}
.cc-read .v {{ font-size:1.55rem; font-weight:700; letter-spacing:-.02em; color:{INK}; margin-top:3px;
    font-variant-numeric:tabular-nums; }}
.cc-read .d {{ font-size:.76rem; color:{INK_3}; margin-top:1px; }}
.cc-sec {{ display:flex; align-items:baseline; gap:12px; font-family:{MONO}; font-size:.68rem; letter-spacing:.14em;
    text-transform:uppercase; color:{INK_3}; border-bottom:1px solid {LINE}; padding-bottom:8px; margin:0 0 4px; }}
.cc-sec b {{ color:{INK}; font-weight:600; }} .cc-sec .ix {{ color:{ACCENT}; }}
.cc-sec .r {{ margin-left:auto; }}
.cc-sec .s {{ font-family:{FONT}; text-transform:none; letter-spacing:0; font-size:.8rem; color:{INK_3}; }}
.cc-board {{ margin:0 0 8px; }}
.cc-row {{ display:grid; grid-template-columns:16px minmax(0,1fr) 74px 54px; gap:10px; align-items:center;
    padding:8px 0; border-bottom:1px solid rgba(28,42,68,.6); font-size:.88rem; }}
.cc-row .g {{ font-size:.7rem; }} .cc-row .n {{ color:{INK}; font-weight:600; white-space:nowrap; overflow:hidden;
    text-overflow:ellipsis; }}
.cc-row .n small {{ color:{INK_3}; font-weight:500; margin-left:6px; font-size:.74rem; }}
.cc-row .bar {{ height:4px; background:{GRID}; border-radius:2px; position:relative; }}
.cc-row .bar span {{ position:absolute; left:0; top:0; bottom:0; border-radius:2px; }}
.cc-row .bar i {{ position:absolute; left:50%; top:-3px; bottom:-3px; width:1px; background:{INK_3}; }}
.cc-row .v {{ text-align:right; color:{INK}; font-weight:700; font-variant-numeric:tabular-nums; }}
.cc-more {{ font-size:.78rem; color:{INK_3}; margin:8px 0 0; }}
.cc-gap {{ height:34px; }}
.cc-strip {{ display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); border-top:1px solid {LINE};
    border-bottom:1px solid {LINE}; margin:6px 0 0; }}
.cc-strip > div {{ padding:14px 18px 14px 0; }}
.cc-strip > div + div {{ border-left:1px solid {LINE}; padding-left:18px; }}
.cc-strip .l {{ font-family:{MONO}; font-size:.62rem; letter-spacing:.12em; text-transform:uppercase; color:{INK_3}; }}
.cc-strip .v {{ font-size:1.35rem; font-weight:700; color:{INK}; margin-top:4px; font-variant-numeric:tabular-nums; }}
.cc-strip .v.t {{ color:{ACCENT}; }}
.cc-strip .d {{ font-size:.75rem; color:{INK_3}; margin-top:2px; line-height:1.4; }}
@media (max-width: 900px) {{
    .cc-title {{ font-size:2rem; }} .cc-big .num {{ font-size:3.8rem; }} .cc-side {{ padding-left:0; }}
    .cc-strip, .cc-strip.cc-kpis {{ grid-template-columns:1fr 1fr; }} .cc-h1 {{ font-size:1.75rem !important; }}
    .cc-board.scroll {{ max-height:none; }}
    .cc-strip > div:nth-child(3) {{ border-left:none; padding-left:0; }}
    .cc-strip > div:nth-child(n+3) {{ border-top:1px solid {LINE}; }}
    .cc-status {{ font-size:.6rem; letter-spacing:.08em; }} .cc-status span {{ white-space:normal; }}
    .cc-maplabel {{ flex-direction:column; gap:2px; }} }}
/* ---------- instrument layer: identity, depth, emphasis ---------- */
.stApp {{ background:
    radial-gradient(1200px 560px at 100% -12%, rgba(34,211,238,.075), transparent 60%),
    radial-gradient(900px 480px at -10% 0%, rgba(45,212,191,.05), transparent 60%),
    linear-gradient(rgba(148,163,184,.022) 1px, transparent 1px) 0 0 / 100% 56px,
    linear-gradient(90deg, rgba(148,163,184,.022) 1px, transparent 1px) 0 0 / 56px 100%, {PAGE}; }}
.cc-eyebrow::before {{ content:""; display:inline-block; width:22px; height:1px; background:{ACCENT};
    vertical-align:middle; margin:0 10px 2px 0; }}
.cc-h1, .cc-title {{ text-wrap:balance; }}
.cc-lede {{ text-wrap:pretty; }}
.cc-sec .ix {{ border:1px solid rgba(45,212,191,.35); background:rgba(45,212,191,.07); padding:1px 6px;
    border-radius:3px; font-size:.62rem; letter-spacing:.08em; }}
.cc-sec {{ border-bottom-color:{LINE}; }}
/* framed instrument panels: hairline frame, accent corner marks, layered surface */
.st-key-cc_map, .st-key-cc_side {{
    --cm: rgba(45,212,191,.6);
    background:
      linear-gradient(var(--cm),var(--cm)) top left / 12px 1px no-repeat,
      linear-gradient(var(--cm),var(--cm)) top left / 1px 12px no-repeat,
      linear-gradient(var(--cm),var(--cm)) top right / 12px 1px no-repeat,
      linear-gradient(var(--cm),var(--cm)) top right / 1px 12px no-repeat,
      linear-gradient(var(--cm),var(--cm)) bottom left / 12px 1px no-repeat,
      linear-gradient(var(--cm),var(--cm)) bottom left / 1px 12px no-repeat,
      linear-gradient(var(--cm),var(--cm)) bottom right / 12px 1px no-repeat,
      linear-gradient(var(--cm),var(--cm)) bottom right / 1px 12px no-repeat,
      linear-gradient(180deg, rgba(15,25,45,.92) 0%, rgba(8,13,25,.96) 100%) !important;
    border:1px solid {LINE} !important; border-radius:3px !important;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.04), 0 30px 70px -40px rgba(0,0,0,.9),
                0 0 0 1px rgba(34,211,238,.025) !important; }}
.st-key-cc_map {{ gap:0 !important; padding:0 !important; overflow:hidden; }}
.st-key-cc_map [data-testid="stMarkdownContainer"] {{ margin-bottom:0 !important; }}
.cc-more {{ margin:8px 0 6px; line-height:1.45; }}
.st-key-cc_map [data-testid="stPlotlyChart"] {{ background:#05090F; }}
.st-key-cc_side {{ padding:18px 20px 16px !important; gap:.6rem !important; }}
.cc-side {{ padding-left:0; }}
.cc-mapbar {{ display:flex; flex-wrap:wrap; justify-content:space-between; gap:4px 16px; font-family:{MONO};
    font-size:.66rem; letter-spacing:.13em; text-transform:uppercase; color:{INK_3}; padding:11px 14px;
    border-bottom:1px solid {LINE}; background:rgba(255,255,255,.015); }}
.cc-mapbar b {{ color:{INK}; font-weight:600; }}
.cc-mapbar .ix {{ color:{ACCENT}; border:1px solid rgba(45,212,191,.35); background:rgba(45,212,191,.07);
    padding:1px 6px; border-radius:3px; margin-right:8px; font-size:.6rem; }}
.cc-mapfoot {{ padding:10px 14px 12px; border-top:1px solid {LINE}; background:rgba(255,255,255,.012); }}
.cc-mapfoot .cc-legend {{ margin:0 0 4px; }} .cc-mapfoot .k {{ color:{INK_3}; font-size:.74rem; line-height:1.45; }}
.cc-legend b {{ color:{INK}; font-weight:700; margin-left:2px; font-variant-numeric:tabular-nums; }}
.cc-big {{ margin:10px 0 2px; }}
.cc-big .num {{ text-shadow: 0 0 42px rgba(239,90,91,.38); }}
.cc-astrip {{ display:flex; gap:2px; height:10px; margin:16px 0 7px; }}
.cc-astrip i {{ flex:1; border-radius:1px; opacity:.95; }}
.cc-akeys {{ display:flex; flex-wrap:wrap; gap:4px 16px; font-family:{MONO}; font-size:.62rem; letter-spacing:.1em;
    text-transform:uppercase; color:{INK_3}; }}
.cc-akeys b {{ color:{INK}; font-weight:600; }}
.cc-trend {{ margin:16px 0 0; padding:10px 0 0; border-top:1px solid {LINE}; }}
.cc-trend .l {{ display:flex; justify-content:space-between; gap:10px; font-family:{MONO}; font-size:.58rem;
    letter-spacing:.11em; text-transform:uppercase; color:{INK_3}; margin-bottom:6px; }}
.cc-spark {{ display:block; width:100%; height:46px; }}
.cc-reads {{ margin:12px 0 20px; }}
.cc-grp {{ display:flex; align-items:center; gap:8px; font-family:{MONO}; font-size:.6rem; letter-spacing:.15em;
    text-transform:uppercase; color:var(--c); margin:12px 0 0; padding-bottom:3px; }}
.cc-grp b {{ color:{INK}; font-weight:600; }}
.cc-grp i {{ flex:1; height:1px; background:linear-gradient(90deg, var(--c), transparent); opacity:.35; }}
.cc-row {{ grid-template-columns:20px 12px minmax(0,1fr) 64px 44px; padding:6px 0; }}
.cc-row .k {{ font-family:{MONO}; font-size:.64rem; color:{INK_3}; }}
.cc-row .n small {{ display:block; margin:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; font-size:.7rem; font-variant-numeric:tabular-nums; }}
.cc-row .bar i {{ background:{INK_3}; }} .cc-row .bar i.h {{ background:{ALERT['High']['text']}; opacity:.7; }}
.cc-row:hover {{ background:rgba(255,255,255,.025); }}
.cc-board.scroll .cc-row {{ grid-template-columns:20px 12px minmax(0,1fr) 56px 40px; }}
.cc-alert {{ display:grid; grid-template-columns:auto minmax(0,1fr); gap:10px 26px; align-items:center;
    border:1px solid {LINE}; border-left:3px solid var(--c); padding:14px 18px; margin:2px 0 22px; border-radius:3px;
    background: linear-gradient(90deg, color-mix(in srgb, var(--c) 13%, transparent), rgba(255,255,255,.01) 60%); }}
.cc-alert .nums {{ display:flex; gap:22px; }}
.cc-alert .nums b {{ display:block; font-size:2rem; line-height:1; font-weight:800; color:var(--c);
    font-variant-numeric:tabular-nums; letter-spacing:-.03em; }}
.cc-alert .nums span {{ display:block; margin-top:5px; font-family:{MONO}; font-size:.58rem; letter-spacing:.13em;
    text-transform:uppercase; color:{INK_3}; white-space:nowrap; }}
.cc-alert .msg {{ font-size:.87rem; line-height:1.55; }}
.cc-strip {{ background: linear-gradient(180deg, rgba(255,255,255,.02), rgba(255,255,255,0)); }}
.cc-strip .v {{ font-size:1.5rem; letter-spacing:-.02em; }}
.cc-status {{ background: linear-gradient(90deg, rgba(45,212,191,.05), transparent 40%); padding-left:8px; padding-right:8px; }}
.side-meta {{ border-radius:3px; border-left:2px solid {ACCENT}; background:rgba(255,255,255,.015); }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a {{ border-radius:3px; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {{
    box-shadow: inset 2px 0 0 {ACCENT}; background: linear-gradient(90deg, rgba(45,212,191,.14), rgba(45,212,191,.02)); }}
[data-testid="stSegmentedControl"] button {{ border-radius:3px !important; }}
@media (max-width: 900px) {{
    .st-key-cc_side {{ padding:14px 14px 12px !important; }}
    .cc-alert {{ grid-template-columns:1fr; gap:12px; padding:12px 14px; }}
    .cc-alert .nums b {{ font-size:1.6rem; }}
    .cc-row, .cc-board.scroll .cc-row {{ grid-template-columns:18px 12px minmax(0,1fr) 54px 40px; gap:8px; }}
    .cc-mapbar {{ font-size:.58rem; letter-spacing:.09em; padding:9px 10px; }}
    .cc-mapfoot {{ padding:9px 10px 10px; }} }}
</style>
"""
