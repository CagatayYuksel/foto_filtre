import numpy as np

from src.core.islemler import gri


def histogram(d: np.ndarray) -> np.ndarray:
    """0–255 arasındaki her parlaklıktan kaç piksel var?"""
    g = gri(d)[:, :, 0]
    sayilar, _ = np.histogram(g, bins=256, range=(0, 256))
    return sayilar