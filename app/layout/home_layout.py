from dash import html

home_layout = html.Div(
    id="home-container",
    children=[
        # ============================
        # HERO SECTION
        # ============================
        html.Div(
            id="hero-section",
            children=[
                html.Div(
                    id="hero-text",
                    children=[
                        html.H1("BRUNO"),
                        html.H3("Numerical Analysis Engine"),
                        html.P(
                            "Una plataforma modular para resolver problemas de "
                            "Interpolación, Integración, Derivación, Sistemas Lineales "
                            "y Ecuaciones Diferenciales."
                        ),
                        html.Button(
                            "Comenzar", id="home-start-btn", className="primary-btn"
                        ),
                    ],
                ),
                html.Div(
                    id="hero-graphic",
                    children=[html.Img(src="/assets/hero2.png", className="hero-img")],
                ),
            ],
        ),
        # ============================
        # MODULE GRID
        # ============================
        html.Div(
            id="module-grid",
            children=[
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Interpolación"),
                        html.P("Newton, Lagrange, Splines Cúbicos."),
                        html.Button(
                            "Ir al módulo",
                            id="go-interpolation",
                            className="secondary-btn",
                        ),
                    ],
                ),
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Integración"),
                        html.P("Simpson, Trapecio, Combinaciones."),
                        html.Button(
                            "Ir al módulo",
                            id="go-integration",
                            className="secondary-btn",
                        ),
                    ],
                ),
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Linear Algebra"),
                        html.P("Solution to Linear Systems and Matrix Operations"),
                        html.Button(
                            "Ir al módulo",
                            id="go-linear-algebra",
                            className="secondary-btn",
                        ),
                    ],
                ),
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Numerical Derivative"),
                        html.P("Diferencias finitas, derivación simbólica."),
                        html.Button(
                            "Ir al módulo",
                            id="go-numerical-derivative",
                            className="secondary-btn",
                        ),
                    ],
                ),
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Nonlinear Equations"),
                        html.P(
                            "Bisección, Falsa Posición, Secante, Newton y Punto Fijo."
                        ),
                        html.Button(
                            "Ir al módulo", id="go-nonlinear", className="secondary-btn"
                        ),
                    ],
                ),
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Differential Equations (IVP)"),
                        html.P("Punto Fijo, Euler, Runge–Kutta."),
                        html.Button(
                            "Ir al módulo", id="go-ode-ivp", className="secondary-btn"
                        ),
                    ],
                ),
                html.Div(
                    className="module-card",
                    children=[
                        html.H3("Differential Equations (BVP)"),
                        html.P("Shooting, Diferencias Finitas."),
                        html.Button(
                            "Ir al módulo", id="go-ode-bvp", className="secondary-btn"
                        ),
                    ],
                ),
            ],
        ),
        # ============================
        # DOCUMENTATION SECTION
        # ============================
        html.Div(
            id="docs-section",
            children=[
                html.H2("Documentación"),
                html.P(
                    "Consulta la documentación oficial de NA‑Engine, ejemplos, "
                    "tutoriales y referencias matemáticas."
                ),
                html.Button(
                    "Abrir Documentación", id="open-docs", className="primary-btn"
                ),
            ],
        ),
        # ============================
        # FOOTER
        # ============================
        html.Footer(
            id="footer",
            children=[
                html.P("Desarrollado por Carlos Axel Espinosa Ramírez"),
                html.P("NA‑Engine © 2026 — MIT License"),
                html.Button("About", id="go-about", className="primary-btn"),
            ],
        ),
    ],
)
