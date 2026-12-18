import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from src.core.islemler import gri

def konvolusyon(g: np.ndarray, cekirdek: np.ndarray) -> np.ndarray:
    """Tek kanallı görüntüde 3×3 çekirdek gezdirir."""
    p = np.pad(g.astype(np.float64), 1, mode="edge")
    pencereler = sliding_window_view(p, (3, 3))
    return (pencereler * cekirdek).sum(axis=(2, 3))


def kenar(d: np.ndarray) -> np.ndarray:
    """Sobel kenar bulma."""
    g = gri(d)[:, :, 0]
    sx = np.array([[-1, 0, 1],
                   [-2, 0, 2],
                   [-1, 0, 1]])
    gx = konvolusyon(g, sx)
    gy = konvolusyon(g, sx.T)
    k = np.clip(np.hypot(gx, gy), 0, 255).astype(np.uint8)
    return np.stack([k, k, k], axis=2)
