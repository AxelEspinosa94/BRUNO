from dash import html

from app.tooltips import get_tooltip
from core.ui.styled_components import styled_input, styled_radioitems
from core.ui.tooltips import Tooltip


def _label(text, tooltip_key):
    return html.Div(
        className="label-with-tooltip",
        children=[
            html.Div(text, className="na-label"),
            Tooltip(get_tooltip(tooltip_key)).render(),
        ],
    )


def _pair(
    left_label, left_id, left_placeholder, right_label, right_id, right_placeholder
):
    return html.Div(
        className="input-row",
        children=[
            html.Div(left_label, className="na-label bound-level"),
            styled_input(id=left_id, type="number", placeholder=left_placeholder),
            html.Div(right_label, className="na-label bound-level"),
            styled_input(id=right_id, type="number", placeholder=right_placeholder),
        ],
    )


# ───────────────────────────────────────────────
# Ajustes para problemas no lineales
# ───────────────────────────────────────────────
def _iteration_settings():
    return html.Div(
        id="bvp-iteration-wrap",
        children=[
            _label("Nonlinear problems (optional)", "bvp-iteration"),
            html.Div(
                id="bvp-iter-method-wrap",
                children=[
                    _label("Root finder", "bvp-iter-method"),
                    styled_radioitems(
                        id="bvp-iter-method",
                        options=[
                            {"label": "Newton", "value": "newton"},
                            {"label": "Secant", "value": "secant"},
                        ],
                        value="newton",
                    ),
                ],
            ),
            html.Div(
                className="input-row",
                children=[
                    html.Div("tol", className="na-label bound-level"),
                    styled_input(id="bvp-tol", type="number", placeholder="1e-10"),
                    html.Div("max iter", className="na-label bound-level"),
                    styled_input(id="bvp-max-iter", type="number", placeholder="50"),
                ],
            ),
            html.Div(
                id="bvp-initial-slope-wrap",
                children=[
                    _label("Initial slope y'(a) (optional)", "bvp-initial-slope"),
                    styled_input(
                        id="bvp-initial-slope",
                        type="number",
                        placeholder="(β − α)/(b − a)",
                    ),
                ],
            ),
        ],
    )


# ───────────────────────────────────────────────
# Área dinámica de input (contenedores predefinidos)
# ───────────────────────────────────────────────
def bvp_input_area():
    return html.Div(
        id="bvp-input-area",
        className="module-card input-area",
        children=[
            html.Div(
                id="bvp-mode-function",
                hidden=True,
                children=[
                    # Ecuación y'' = f(x, y, y1)
                    _label("Equation y'' = f(x, y, y1)", "bvp-fn"),
                    html.Div(
                        className="input-row",
                        children=[
                            html.Div("y'' =", className="na-label bound-level"),
                            styled_input(
                                id="bvp-fn",
                                type="text",
                                placeholder="ex: -2/x*y1 + 2/x**2*y + sin(log(x))/x**2",
                            ),
                        ],
                    ),
                    # Intervalo y condiciones de frontera
                    _label("Interval [a, b]", "bvp-interval"),
                    _pair("a", "bvp-a", "a", "b", "bvp-b", "b"),
                    _label("Boundary conditions", "bvp-boundary"),
                    _pair("y(a) =", "bvp-alpha", "α", "y(b) =", "bvp-beta", "β"),
                    # Paso: por n o por h
                    _label("Step definition", "bvp-step-by"),
                    styled_radioitems(
                        id="bvp-step-by",
                        options=[
                            {"label": "Number of steps (n)", "value": "n"},
                            {"label": "Step size (h)", "value": "h"},
                        ],
                        value="n",
                    ),
                    html.Div(
                        id="bvp-n-wrap",
                        children=[
                            _label("Number of steps (n)", "bvp-n"),
                            styled_input(
                                id="bvp-n", type="number", placeholder="ej: 20"
                            ),
                        ],
                    ),
                    html.Div(
                        id="bvp-h-wrap",
                        hidden=True,
                        children=[
                            _label("Step size (h)", "bvp-h"),
                            styled_input(
                                id="bvp-h", type="number", placeholder="ej: 0.1"
                            ),
                        ],
                    ),
                    _iteration_settings(),
                ],
            )
        ],
    )
