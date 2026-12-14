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
</style>
"""
