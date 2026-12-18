import os
import sys
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox

import numpy as np
from PIL import Image, ImageTk

from src.core import konvolusyon as K  # noqa: E402

from src.core import histogram as H  # noqa: E402

# Dosya doğrudan çalıştırılırsa da 'src' paketini bulabilsin
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from src.core import islemler as F  # noqa: E402
from src.core import boya as B  # noqa: E402

AZAMI_GENISLIK = 900   # ekranda gösterim sınırı (orijinal dizi küçülmez)
AZAMI_YUKSEKLIK = 600


class Uygulama:
    def __init__(self, kok: tk.Tk) -> None:
        self.kok = kok
        self.hist_tuval = tk.Canvas(kok, width=512, height=100,
                            bg="white", highlightthickness=0)
        self.hist_tuval.pack(padx=8, pady=4)
        self.orijinal = None   # ilk yüklenen görüntü (Sıfırla buna döner)
        self.taban = None      # kaydırıcının üstüne bindiği görüntü
        self.dizi = None       # ekranda görünen güncel görüntü
        self.tk_resim = None   # PhotoImage referansı (yoksa silinir!)

            

        # Dosya işlemleri
        self._buton_cubugu([
            ('📂 Aç',      self.ac),
            ('💾 Kaydet',  self.kaydet),
            ('⟲ Sıfırla', self.sifirla),
        ])

        # Filtreler
        self._buton_cubugu([
            ('Gri',          lambda: self.uygula(F.gri)),
            ('Negatif',      lambda: self.uygula(F.negatif)),
            ('Kenar',        lambda: self.uygula(K.kenar)),
            ('Keskinleştir', lambda: self.uygula(F.keskinlestir)),
            ('↻ Döndür',     lambda: self.uygula(F.dondur)),
            ('⇄ Aynala',     lambda: self.uygula(F.aynala)),
        ])
        self._buton_cubugu([
            ('Sepya',    lambda: self.uygula(F.sepya)),
            ('Eşik',     lambda: self.uygula(F.esik)),
            ('Bulanık',  lambda: self.uygula(F.bulanik)),
        ])

        # Parlaklık kaydırıcısı
        cerceve = tk.Frame(kok)
        cerceve.pack(fill='x', padx=8, pady=4)
        tk.Label(cerceve, text="Parlaklık:").pack(side='left')
        self.kaydirici = tk.Scale(cerceve, from_=-100, to=100,
                                  orient='horizontal', command=self.kaydir)
        self.kaydirici.pack(side='left', fill='x', expand=True)

        # Damga
        damga_cercevesi = tk.Frame(kok)
        damga_cercevesi.pack(fill='x', padx=8, pady=4)
        tk.Label(damga_cercevesi, text="Damga metni:").pack(side='left')
        self.damga_metni = tk.Entry(damga_cercevesi)
        self.damga_metni.insert(0, "© Foto Filtre")
        self.damga_metni.pack(side='left', fill='x', expand=True, padx=4)
        tk.Button(damga_cercevesi, text="Damga Ekle",
                  command=self.damga_ekle).pack(side='left')

        # Boya kovası
        self.boya_rengi = (255, 0, 0)
        self.kova_acik = tk.BooleanVar(value=False)
        boya_cercevesi = tk.Frame(kok)
        boya_cercevesi.pack(fill='x', padx=8, pady=4)
        tk.Checkbutton(boya_cercevesi, text="🪣 Kova", variable=self.kova_acik,
                       indicatoron=False).pack(side='left')
        tk.Button(boya_cercevesi, text="Renk Seç",
                  command=self.renk_sec).pack(side='left', padx=4)
        tk.Label(boya_cercevesi, text="Tolerans:").pack(side='left')
        self.tolerans = tk.Scale(boya_cercevesi, from_=0, to=100, orient='horizontal')
        self.tolerans.set(30)
        self.tolerans.pack(side='left', fill='x', expand=True)

        # Görüntü alanı
        self.resim_etiketi = tk.Label(kok, text="Başlamak için 📂 Aç'a tıklayın.",
                                      bg="#222", fg="#ccc", width=80, height=20)
        self.resim_etiketi.pack(padx=8, pady=8)
        self.resim_etiketi.bind("<Button-1>", self.tikla)

        # Durum çubuğu
        self.durum = tk.Label(kok, text="Hazır.", anchor='w', relief='sunken')
        self.durum.pack(fill='x', side='bottom')

    # ---------- arayüz yardımcıları ----------
    def _buton_cubugu(self, butonlar) -> None:
        """(yazı, fonksiyon) çiftlerinden yan yana bir buton satırı kur."""
        satir = tk.Frame(self.kok)
        satir.pack(fill='x', padx=8, pady=2)
        for yazi, fn in butonlar:
            tk.Button(satir, text=yazi, command=fn).pack(side='left', padx=2)

    def goster(self) -> None:
        """Güncel numpy dizisini pencerede göster (büyükse sadece ekranda küçült)."""
        im = Image.fromarray(self.dizi.astype(np.uint8))
        im.thumbnail((AZAMI_GENISLIK, AZAMI_YUKSEKLIK))
        self.gosterim_boyutu = im.size      # tıklamayı gerçek piksele çevirmek için
        self.tk_resim = ImageTk.PhotoImage(im)
        self.resim_etiketi.config(image=self.tk_resim, text="",
                                  width=im.width, height=im.height)
        self.histogram_ciz()

    def histogram_ciz(self) -> None:              # <-- YENİ fonksiyon
        sayilar = H.histogram(self.dizi)
        self.hist_tuval.delete("all")
        en_cok = sayilar.max()
        for i, n in enumerate(sayilar):
            boy = n / en_cok * 100
            self.hist_tuval.create_rectangle(i * 2, 100 - boy, i * 2 + 2, 100,
                                             fill="#444", width=0)    
        

    def _hazir_mi(self) -> bool:
        if self.dizi is None:
            self.durum.config(text="Önce bir resim açın.")
            return False
        return True

    # ---------- dosya işlemleri ----------
    def ac(self) -> None:
        yol = filedialog.askopenfilename(
            filetypes=[("Resimler", "*.jpg *.jpeg *.png *.bmp *.gif"), ("Tümü", "*.*")])
        if not yol:
            return
        try:
            self.orijinal = F.yukle(yol)
        except Exception as hata:
            messagebox.showerror("Hata", f"Resim açılamadı:\n{hata}")
            return
        self.dizi = self.orijinal.copy()
        self.taban = self.dizi.copy()
        self.kaydirici.set(0)
        self.goster()
        self.durum.config(text=f"Açıldı: {os.path.basename(yol)} "
                               f"({self.dizi.shape[1]}×{self.dizi.shape[0]})")

    def kaydet(self) -> None:
        if not self._hazir_mi():
            return
        yol = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("BMP", "*.bmp")])
        if not yol:
            return
        try:
            F.kaydet(self.dizi, yol)
        except Exception as hata:
            messagebox.showerror("Hata", f"Kaydedilemedi:\n{hata}")
            return
        self.durum.config(text=f"Kaydedildi: {os.path.basename(yol)}")

    def sifirla(self) -> None:
        if self.orijinal is None:
            return
        self.dizi = self.orijinal.copy()
        self.taban = self.dizi.copy()
        self.kaydirici.set(0)
        self.goster()
        self.durum.config(text="Orijinal görüntüye dönüldü.")

    # ---------- filtreler ----------
    def uygula(self, fn) -> None:
        """Seçilen filtreyi GÜNCEL görüntüye uygula (filtreler üst üste birikir)."""
        if not self._hazir_mi():
            return
        self.dizi = fn(self.dizi)
        self.taban = self.dizi.copy()     # kaydırıcı bundan sonra bunun üstüne biner
        self.kaydirici.set(0)
        self.goster()
        self.durum.config(text="Filtre uygulandı. (Sıfırla ile orijinale dönebilirsiniz.)")

    def kaydir(self, deger) -> None:
        """Kaydırıcı her oynadığında çalışır: tabana 'deger' kadar parlaklık ekle,
        anında göster. Birikmez — hep taban + güncel kaydırıcı değeri."""
        if self.taban is None:
            return
        self.dizi = F.parlaklik(self.taban, int(deger))
        self.goster()

    # ---------- boya kovası ----------
    def renk_sec(self) -> None:
        rgb, _ = colorchooser.askcolor()
        if rgb:
            self.boya_rengi = tuple(int(c) for c in rgb)

    def tikla(self, olay) -> None:
        """Kova açıkken tıklanan noktadan boyamaya başlar."""
        if not self.kova_acik.get() or self.dizi is None:
            return
        gw, gh = self.gosterim_boyutu
        # resim etiketin ortasında durur; kenar boşluğunu çıkar
        gx = olay.x - (self.resim_etiketi.winfo_width() - gw) // 2
        gy = olay.y - (self.resim_etiketi.winfo_height() - gh) // 2
        if not (0 <= gx < gw and 0 <= gy < gh):
            return
        h, w = self.dizi.shape[:2]
        x, y = gx * w // gw, gy * h // gh          # ekran → gerçek piksel
        self.uygula(lambda d: B.boya_kovasi(d, x, y, self.boya_rengi,
                                            self.tolerans.get()))

    def damga_ekle(self) -> None:
        """Metin kutusundaki yazıyı görüntüye damga olarak bas."""
        if not self._hazir_mi():
            return
        metin = self.damga_metni.get().strip() or "© Foto Filtre"
        self.dizi = F.damga(self.dizi, metin)
        self.taban = self.dizi.copy()
        self.kaydirici.set(0)
        self.goster()
        self.durum.config(text=f"Damga eklendi: “{metin}”")


def calistir() -> None:
    kok = tk.Tk()
    kok.title('Mini Foto Filtre')
    Uygulama(kok)
    kok.mainloop()   # en sonda: pencere kapanana kadar burada bekler


if __name__ == "__main__":
    calistir()
