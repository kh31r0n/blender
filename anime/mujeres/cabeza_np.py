"""El mismo «paso» de anime/cabeza.py, sin depender de Blender."""
import numpy as np
def paso(x, a, b): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
