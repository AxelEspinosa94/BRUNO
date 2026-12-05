# ============================================================
# Tooltips — ODE Boundary Value Problems (ode_bvp) Module
# ============================================================

TOOLTIPS = {
    # ───────────────────────────────────────────────
    # Selector de método
    # ───────────────────────────────────────────────
    "bvp-method": (
        "Selecciona el método para resolver el problema de frontera.\n\n"
        "• Shooting: convierte el BVP en problemas de valor inicial (RK4) y ajusta "
        "la pendiente y'(a) hasta cumplir y(b). Orden 4.\n"
        "• Diferencias finitas: resuelve todos los nodos a la vez con un sistema "
        "tridiagonal. Orden 2, más robusto en problemas mal condicionados.\n\n"
        "Si la ecuación es lineal, ambos métodos se resuelven sin iterar."
    ),
    # ───────────────────────────────────────────────
    # Modo de entrada
    # ───────────────────────────────────────────────
    "bvp-input-mode": (
        "El módulo trabaja con ecuaciones de segundo orden y'' = f(x, y, y1) "
        "con condiciones de Dirichlet en ambos extremos."
    ),
    # ───────────────────────────────────────────────
    # Ecuación
    # ───────────────────────────────────────────────
    "bvp-fn": (
        "Escribe solo el lado derecho de y'' = f(x, y, y1).\n\n"
        "• Las derivadas se escriben sin comillas: y1 = y', y2 = y''.\n"
        "• Ej: y'' = -y' + 2y + x  →  -y1 + 2*y + x\n"
        "• Funciones: sin, cos, exp, log, sqrt; constante e = E\n"
        "• Condicionales: Piecewise((1, x < 1), (0, True))\n\n"
        "BRUNO detecta si la ecuación es lineal y elige la variante de cada método."
    ),
    # ───────────────────────────────────────────────
    # Intervalo y condiciones de frontera
    # ───────────────────────────────────────────────
    "bvp-interval": "Intervalo [a, b] del problema; debe cumplirse a < b.",
    "bvp-boundary": (
        "Condiciones de Dirichlet: valor de la solución en cada extremo, "
        "y(a) = α y y(b) = β."
    ),
    # ───────────────────────────────────────────────
    # Paso
    # ───────────────────────────────────────────────
    "bvp-step-by": (
        "Define la malla con el número de pasos n o con el tamaño de paso h. "
        "Ambos están ligados por h = (b - a) / n."
    ),
    "bvp-n": (
        "Número de pasos. Diferencias finitas requiere n ≥ 2 (al menos un nodo "
        "interior). Si el coeficiente de y' es grande, se sugerirá un n mínimo "
        "para evitar oscilaciones."
    ),
    "bvp-h": (
        "Tamaño de paso. Debe dividir exactamente al intervalo; "
        "si no, se sugiere el h válido más cercano."
    ),
    # ───────────────────────────────────────────────
    # Problemas no lineales
    # ───────────────────────────────────────────────
    "bvp-iteration": (
        "Solo se usan si la ecuación es no lineal. Si los dejas vacíos se usan "
        "Newton, tol = 1e-10 y 50 iteraciones."
    ),
    "bvp-iter-method": (
        "Newton converge más rápido (cuadrático) usando las derivadas de f, que "
        "BRUNO calcula simbólicamente. La secante no las necesita, pero suele "
        "requerir más iteraciones."
    ),
    "bvp-initial-slope": (
        "Valor inicial de y'(a) para la iteración del shooting. Por defecto se usa "
        "la pendiente de la recta entre las condiciones de frontera."
    ),
    # ───────────────────────────────────────────────
    # Botón de ejecución
    # ───────────────────────────────────────────────
    "bvp-run-btn": "Resuelve el problema de frontera con el método y los parámetros seleccionados.",
}
