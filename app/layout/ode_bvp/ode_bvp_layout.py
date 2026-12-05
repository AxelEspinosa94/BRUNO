import os

from app.utils.LayoutEngine import LayoutEngine

base = os.path.dirname(__file__)

lE = LayoutEngine(base=base, module="ode_bvp")

ode_bvp_section = lE.build()
