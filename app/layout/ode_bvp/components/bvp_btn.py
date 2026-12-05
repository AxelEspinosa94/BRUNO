from dash import html

from app.tooltips import get_tooltip
from core.ui.styled_components import styled_button
from core.ui.tooltips import Tooltip


# ───────────────────────────────────────────────
# Botón de ejecución
# ───────────────────────────────────────────────
def bvp_run_btn():
    return html.Div(
        className="module-card",
        id="bvp-btn-card",
        hidden=True,
        children=[
            Tooltip(get_tooltip("bvp-run-btn")).render(),
            styled_button("bvp-run-btn", "Calcular"),
        ],
    )
