import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
 
def yukle(yol: str) -> np.ndarray:
    """Dosyadan oku, RGB'ye çevir, numpy dizisi döndür."""
    return np.array(Image.open(yol).convert("RGB"))
 
 
def kaydet(d: np.ndarray, yol: str) -> None:
    """numpy dizisini dosyaya yaz."""
    Image.fromarray(d.astype(np.uint8)).save(yol)


def gri(d: np.ndarray) -> np.ndarray:
    """Gri tonlama. Göz yeşili en çok, maviyi en az görür; bu yüzden
    ağırlıklı ortalama: 0.299·R + 0.587·G + 0.114·B."""
    g = 0.299 * d[:, :, 0] + 0.587 * d[:, :, 1] + 0.114 * d[:, :, 2]
    g = g.astype(np.uint8)
    return np.stack([g, g, g], axis=2)   # üç kanala kopyala (gri de RGB'dir)


def parlaklik(d: np.ndarray, miktar: int) -> np.ndarray:
    """Her piksele 'miktar' ekle/çıkar. 0–255 dışına taşmayı 'clip' önler
    (yoksa 260 değeri 4'e döner = beyaz yerine siyah noktalar)."""
    sonuc = d.astype(np.int16) + miktar
    return np.clip(sonuc, 0, 255).astype(np.uint8)

def negatif(d: np.ndarray) -> np.ndarray:
    """Negatif: her değeri 255'ten çıkar. Siyah↔beyaz, renkler tersine döner."""
    return (255 - d).astype(np.uint8)

def esik(d: np.ndarray, t: int = 128) -> np.ndarray:
    """Eşikleme: önce gri yap, sonra her piksel t'den büyükse BEYAZ değilse SİYAH.
    Fotoğrafı saf siyah-beyaza indirger (ara ton yok)."""
    g = gri(d)[:, :, 0]
    bw = np.where(g >= t, 255, 0).astype(np.uint8)
    return np.stack([bw, bw, bw], axis=2)

def sepya(d: np.ndarray) -> np.ndarray:
    """Sepya (eski fotoğraf tonu): her kanalı üç kanalın ağırlıklı toplamıyla
    yeniden hesapla. Bir 'renk karıştırma' örneği."""
    r, g, b = d[:, :, 0], d[:, :, 1], d[:, :, 2]
    yr = 0.393 * r + 0.769 * g + 0.189 * b
    yg = 0.349 * r + 0.686 * g + 0.168 * b
    yb = 0.272 * r + 0.534 * g + 0.131 * b
    out = np.stack([yr, yg, yb], axis=2)
    return np.clip(out, 0, 255).astype(np.uint8)

def dondur(d: np.ndarray) -> np.ndarray:
    """90° saat yönünde döndür. Dikkat: TEK BİR piksel değeri bile DEĞİŞMEZ —
    sadece piksellerin YERİ değişir (satırlar sütun olur). Renk filtreleri
    değeri değiştirir, bu ise yalnızca dizilimi değiştirir. np.rot90 varsayılan
    olarak sola döndürür; k=-1 ile sağa (saat yönü) döndürürüz. .copy() ile
    diziyi yeniden bitişik (contiguous) yaparız ki Pillow sorunsuz göstersin."""
    return np.rot90(d, k=-1).copy()

def aynala(d: np.ndarray) -> np.ndarray:
    """Yatay aynalama (sağ-sol ters çevir). Döndür gibi GEOMETRİK bir işlem:
    piksel değerleri hiç değişmez, sadece her satır ters çevrilir (ilk sütun
    son sütun olur). np.fliplr tam da bunu yapar; .copy() ile dizi bitişik kalır."""
    return np.fliplr(d).copy()

def bulanik(d: np.ndarray, yaricap: float = 3) -> np.ndarray:
    """Bulanıklaştırma (Gauss). Her piksel komşularının ortalamasına kayar;
    Pillow bu matematiği bizim için yapar."""
    im = Image.fromarray(d).filter(ImageFilter.GaussianBlur(yaricap))
    return np.array(im)
 
def kenar(d: np.ndarray) -> np.ndarray:
    """Kenar bulma: komşu pikseller arasındaki ani değişimleri işaretler.
    Pillow'un FIND_EDGES filtresiyle; sonuç tek kanalı üçe kopyalanır."""
    im = Image.fromarray(d).convert("L").filter(ImageFilter.FIND_EDGES)
    k = np.array(im).astype(np.uint8)
    return np.stack([k, k, k], axis=2)

def keskinlestir(d: np.ndarray) -> np.ndarray:
    """Keskinleştirme. Bulanığın TERSİ: komşu pikseller arası farkları artırır,
    böylece kenarlar/ayrıntılar daha net görünür. Zor matematiği yine Pillow
    yapar (ImageFilter.SHARPEN) — tek satırda çağırırız."""
    im = Image.fromarray(d).filter(ImageFilter.SHARPEN)
    return np.array(im)

def damga(d: np.ndarray, metin: str = "© Foto Filtre") -> np.ndarray:
    """Görüntünün sağ-alt köşesine yarı saydam bir metin DAMGASI basar.
    Fikir: ayrı bir şeffaf 'katman'a yaz, sonra iki katmanı üst üste bindir
    (alpha_composite). Böylece damga yarı saydam görünür — altındaki foto sezilir."""
    im = Image.fromarray(d.astype(np.uint8)).convert("RGBA")
    h, w = d.shape[0], d.shape[1]
    punto = max(14, w // 16)
    try:
        font = ImageFont.truetype("arialbd.ttf", punto)
    except OSError:
        font = ImageFont.load_default()
 
    katman = Image.new("RGBA", im.size, (0, 0, 0, 0))     # tamamen şeffaf
    ciz = ImageDraw.Draw(katman)
    sol, ust, sag, alt = ciz.textbbox((0, 0), metin, font=font)
    tw, th = sag - sol, alt - ust
    pay = punto // 3
    x, y = w - tw - 2 * pay - 6, h - th - 2 * pay - 6
    ciz.rectangle([x - pay, y - pay, x + tw + pay, y + th + pay],
                  fill=(0, 0, 0, 110))                     # yarı saydam koyu şerit
    ciz.text((x - sol, y - ust), metin, fill=(255, 255, 255, 235), font=font)
 
    return np.array(Image.alpha_composite(im, katman).convert("RGB"))


