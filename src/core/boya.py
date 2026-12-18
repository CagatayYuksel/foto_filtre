"""Boya kovası: graf gezinme (BFS). Her piksel bir düğüm, 4 komşusu kenarlarıdır."""
from collections import deque

import numpy as np


def boya_kovasi(d: np.ndarray, x: int, y: int, renk, tolerans: int = 30) -> np.ndarray:
    """(x, y)'den başlayıp benzer renkli, bitişik pikselleri boyar.

    Benzerlik hep TIKLANAN pikselin rengine göre ölçülür; her kanal en fazla
    'tolerans' kadar farklı olabilir. Özyineleme büyük alanlarda RecursionError
    verdiği için kuyruk kullanılır."""
    h, w = d.shape[:2]
    hedef = d[y, x].astype(np.int16)          # int16: fark eksiye düşebilsin
    uygun = np.all(np.abs(d.astype(np.int16) - hedef) <= tolerans, axis=2)

    ziyaret = np.zeros((h, w), dtype=bool)
    ziyaret[y, x] = True
    kuyruk = deque([(y, x)])

    while kuyruk:
        cy, cx = kuyruk.popleft()             # pop() kullanılsaydı DFS olurdu
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and uygun[ny, nx] and not ziyaret[ny, nx]:
                ziyaret[ny, nx] = True        # kuyruğa girerken işaretle
                kuyruk.append((ny, nx))

    sonuc = d.copy()
    sonuc[ziyaret] = renk
    return sonuc
