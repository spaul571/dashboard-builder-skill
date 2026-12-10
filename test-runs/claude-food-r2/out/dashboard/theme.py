"""Colours and the base Plotly layout for every chart (light theme, carried over from the bangladesh-crime-viz site)."""

FONT = '"Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif'
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, OTHER = "#e1e0d9", "#c3c2b7", "#c9c8c1"
# categorical slots: blue, orange, aqua, yellow, magenta, green, violet, red
CAT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
# sequential blue ramp, low -> high
SEQ = ["#f2f7fd", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def scale(colors):
    return [[i / (len(colors) - 1), c] for i, c in enumerate(colors)]


def layout(**kw):
    """Base layout shared by all charts; titles live outside the figure."""
    axis = dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks="", automargin=True,
                tickfont=dict(color=INK2), title=dict(font=dict(color=INK2, size=12)))
    base = dict(
        font=dict(family=FONT, size=13, color=INK2),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=CAT, height=380, margin=dict(l=8, r=16, t=36, b=8),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=AXIS, font=dict(family=FONT, size=13, color=INK)),
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom", bgcolor="rgba(0,0,0,0)",
                    font=dict(size=12, color=INK2)),
        xaxis=dict(axis, showgrid=False), yaxis=dict(axis, showgrid=True),
        hovermode="closest",
    )
    for key in ("xaxis", "yaxis", "legend"):
        base[key].update(kw.pop(key, {}))
    base.update(kw)
    return base
