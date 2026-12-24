"""Logika identifikasi yang dipakai aplikasi. Semua langkah sama dengan Bagian 11 dan 13 notebook penelitian."""
import json
import re
import threading
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from ultralytics import YOLO

FOLDER = Path(__file__).parent
WARNA_KOTAK = (68, 181, 242)   # BGR: emas prada


def muat_konfigurasi():
    cfg = json.load(open(FOLDER / 'konfigurasi_aplikasi.json', encoding='utf-8'))
    # pemisah kolom dideteksi otomatis (koma atau titik koma dari Excel), nama kolom tidak peka huruf besar
    info = pd.read_csv(FOLDER / 'info_tokoh.csv', sep=None, engine='python', encoding='utf-8-sig')
    info.columns = [str(c).strip().lower() for c in info.columns]
    info = info.dropna(subset=['tokoh'])
    info['tokoh'] = info['tokoh'].astype(str).str.strip()
    info = info.set_index('tokoh')
    assert list(info.index) == list(cfg['kelas']) or set(info.index) == set(cfg['kelas']), \
        'Nama tokoh di info_tokoh.csv harus sama dengan kelas model.'
    return cfg, info


def muat_model():
    return YOLO(str(FOLDER / 'best.pt'))


def resize_max(im, sisi):
    s = sisi / max(im.shape[:2])
    return cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else im


def prapros(bgr, cfg):
    """Sama dengan training: sisi terpanjang diperkecil ke store_side, lalu CLAHE jika versi CLAHE yang terpilih."""
    bgr = resize_max(bgr, cfg['store_side'])
    if cfg.get('preprocessing') == 'clahe':
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        lab[..., 0] = cv2.createCLAHE(clipLimit=cfg['clahe']['clip'], tileGridSize=(cfg['clahe']['tile'],) * 2).apply(lab[..., 0])
        bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    return bgr


def prediksi(model, bgr, cfg):
    """Tokoh = kelas kotak dengan keyakinan tertinggi (aturan notebook Bagian 9). Mengembalikan foto yang sudah dipraproses."""
    foto = prapros(bgr, cfg)
    r = model.predict(foto, imgsz=cfg['imgsz'], conf=0.01, max_det=300, verbose=False)[0]
    if len(r.boxes) == 0:
        return dict(foto=foto, kelas=-1, tokoh=None, keyakinan=0.0, kotak=[], jumlah_ornamen=0)
    k = int(r.boxes.conf.argmax())
    kelas = int(r.boxes.cls[k])
    pilih = (r.boxes.cls == kelas) & (r.boxes.conf >= cfg['conf'])
    urut = r.boxes.conf[pilih].argsort(descending=True)
    kotak = r.boxes.xyxyn[pilih][urut].tolist() or [r.boxes.xyxyn[k].tolist()]
    return dict(foto=foto, kelas=kelas, tokoh=cfg['kelas'][kelas], keyakinan=float(r.boxes.conf[k]), kotak=kotak,
                jumlah_ornamen=int(pilih.sum()))


def gambar_kotak(bgr, kotak, maks=5, tebal=None):
    im = bgr.copy(); h, w = im.shape[:2]
    t = tebal or max(2, round(max(h, w) / 260))
    for x1, y1, x2, y2 in kotak[:maks]:
        cv2.rectangle(im, (int(x1 * w), int(y1 * h)), (int(x2 * w), int(y2 * h)), WARNA_KOTAK, t, cv2.LINE_AA)
    return im


class EigenCAM:
    """Sama dengan notebook Bagian 11.1: komponen SVD pertama dari aktivasi lapisan 16, 19, 22 (dipusatkan), tandanya
    disamakan dengan skor deteksi model pada grid yang sama, lalu tiga peta diskalakan 0-1 dan dirata-rata."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.net = YOLO(str(FOLDER / 'best.pt')).model.eval().float()
        self.akt = {}
        self.kunci = threading.Lock()   # hook menyimpan aktivasi di objek ini, jadi satu permintaan sekali jalan
        for k in cfg['cam_layers']:
            self.net.model[k].register_forward_hook(lambda m, i, o, k=k: self.akt.__setitem__(k, o.detach()))

    @staticmethod
    def proyeksi(a, acuan):
        X = a.reshape(a.shape[0], -1).T.double()
        Xc = X - X.mean(0)
        _, _, Vt = torch.linalg.svd(Xc, full_matrices=False)
        p = Xc @ Vt[0]
        if torch.corrcoef(torch.stack([p, acuan.double()]))[0, 1] < 0:
            p = -p
        return p.reshape(a.shape[1:]).float().numpy()

    def __call__(self, bgr):
        with self.kunci:
            return self._hitung(bgr)

    def _hitung(self, bgr):
        s = self.cfg['imgsz']
        h, w = bgr.shape[:2]; r = min(s / h, s / w); nw, nh = round(w * r), round(h * r)
        top, left = round((s - nh) / 2 - 0.1), round((s - nw) / 2 - 0.1)
        lb = cv2.copyMakeBorder(cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_LINEAR), top, s - nh - top, left, s - nw - left,
                                cv2.BORDER_CONSTANT, value=(114, 114, 114))
        t = (torch.from_numpy(cv2.cvtColor(lb, cv2.COLOR_BGR2RGB)).permute(2, 0, 1).float() / 255.0)[None]
        with torch.no_grad():
            keluar = self.net(t)
        y = keluar[0] if isinstance(keluar, (tuple, list)) else keluar
        skor = y[0, 4:].max(0).values
        ukuran = [self.akt[k].shape[-1] * self.akt[k].shape[-2] for k in self.cfg['cam_layers']]
        assert sum(ukuran) == skor.numel(), 'Lapisan Eigen-CAM harus berurutan sama dengan grid P3, P4, P5 pada Detect.'
        peta = []
        for k, sk in zip(self.cfg['cam_layers'], torch.split(skor, ukuran)):
            m = cv2.resize(self.proyeksi(self.akt[k][0], sk), (s, s), interpolation=cv2.INTER_CUBIC)
            peta.append((m - m.min()) / (np.ptp(m) + 1e-12))
        cam = np.mean(peta, 0)
        cam = (cam - cam.min()) / (np.ptp(cam) + 1e-12)
        cam = cv2.resize(cam[top:top + nh, left:left + nw], (w, h), interpolation=cv2.INTER_LINEAR)
        return np.clip(cam, 0, 1)


def tumpuk_heatmap(bgr, cam):
    warna = cv2.applyColorMap((cam * 255).astype(np.uint8), cv2.COLORMAP_JET)
    return cv2.addWeighted(bgr, 0.55, warna, 0.45, 0)


def ke_rgb(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


# ---------------------------------------------------------------- kartu hasil yang bisa diunduh
from datetime import datetime, timedelta, timezone
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

ASET = FOLDER / 'aset'
BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']
WIB = timezone(timedelta(hours=7), 'WIB')   # sama dengan Asia/Jakarta; tidak bergantung pada jam server


def _huruf(nama, ukuran):
    try:
        return ImageFont.truetype(str(ASET / nama), ukuran)
    except OSError:
        return ImageFont.load_default(ukuran)


def _bungkus(teks, huruf, lebar, draw):
    baris, kini = [], ''
    for kata in str(teks).split():
        uji = (kini + ' ' + kata).strip()
        if draw.textlength(uji, font=huruf) <= lebar:
            kini = uji
        else:
            baris.append(kini); kini = kata
    if kini:
        baris.append(kini)
    return baris



def _token(teks):
    """Pecah teks menjadi (kata, miring). Bagian yang diapit *bintang* ditandai miring."""
    hasil, miring = [], False
    for bagian in re.split(r'(\*)', str(teks)):
        if bagian == '*':
            miring = not miring; continue
        hasil += [(k, miring) for k in bagian.split()]
    return hasil


def _bungkus_rata(teks, f_biasa, f_miring, lebar, draw):
    baris, kini, w = [], [], 0
    spasi = draw.textlength(' ', font=f_biasa)
    for kata, mir in _token(teks):
        wk = draw.textlength(kata, font=f_miring if mir else f_biasa)
        if kini and w + spasi + wk > lebar:
            baris.append(kini); kini, w = [], 0
        w += (spasi if kini else 0) + wk
        kini.append((kata, mir, wk))
    if kini:
        baris.append(kini)
    return baris


def _tulis_rata(draw, x, y, baris, lebar, f_biasa, f_miring, lh, warna):
    """Tulis baris rata kanan-kiri; baris terakhir rata kiri."""
    spasi = draw.textlength(' ', font=f_biasa)
    for i, b in enumerate(baris):
        total = sum(w for _, _, w in b)
        celah = (lebar - total) / (len(b) - 1) if i < len(baris) - 1 and len(b) > 1 else spasi
        cx = x
        for kata, mir, w in b:
            draw.text((cx, y), kata, font=f_miring if mir else f_biasa, fill=warna)
            cx += w + celah
        y += lh
    return y


SOGAN, SOGAN2, EMAS, EMAS_MUDA, EMAS_TEKS = (43, 27, 17), (58, 38, 23), (201, 151, 63), (226, 184, 102), (138, 98, 32)
KREM, KREM_TUA, TINTA, REDUP, GARIS = (247, 241, 230), (243, 231, 208), (34, 22, 14), (110, 92, 76), (230, 218, 198)


def _kurva(p0, p1, p2, p3, n=24):
    u = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return [tuple(v) for v in ((1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * p3)]


def _gunungan(draw, x, y, lebar, isi, garis):
    """Gunungan sederhana (sama dengan logo di aplikasi), viewBox 100x140 diskalakan ke lebar."""
    k = lebar / 100
    P = lambda a, b: (x + a * k, y + b * k)
    badan = (_kurva((50, 3), (62, 20), (80, 42), (88, 68)) + _kurva((88, 68), (93, 86), (88, 102), (76, 112))
             + [(76, 122), (24, 122), (24, 112)] + _kurva((24, 112), (12, 102), (7, 86), (12, 68)) + _kurva((12, 68), (20, 42), (38, 20), (50, 3)))
    draw.polygon([P(a, b) for a, b in badan], fill=isi)
    w = max(1, round(3.2 * k))
    for a, b, c, d_ in [(50, 30, 50, 118), (50, 58, 36, 46), (50, 58, 64, 46), (50, 80, 32, 66), (50, 80, 68, 66), (50, 100, 30, 88), (50, 100, 70, 88)]:
        draw.line([P(a, b), P(c, d_)], fill=garis, width=w)
    draw.rounded_rectangle([P(18, 122), P(82, 129)], radius=2 * k, fill=isi)
    draw.rounded_rectangle([P(10, 131), P(90, 137)], radius=2 * k, fill=isi)


def _logo(sisi):
    """Logo Rupawara: kotak sogan bersudut bulat, gunungan emas di tengah, garis emas tipis di tepi."""
    k = 4
    S = sisi * k
    gb = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(gb)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * .28), fill=SOGAN + (255,), outline=EMAS + (150,), width=k)
    lebar = S * .5
    _gunungan(d, (S - lebar) / 2, (S - lebar * 1.4) / 2, lebar, EMAS + (255,), SOGAN + (255,))
    return gb.resize((sisi, sisi), Image.LANCZOS)


def _kawung(ukuran, warna, alfa, jarak=88):
    """Lapisan motif kawung transparan, dipakai samar sebagai tekstur."""
    lap = Image.new('RGBA', ukuran, (0, 0, 0, 0))
    d = ImageDraw.Draw(lap)
    c = warna + (alfa,)
    for cy in range(0, ukuran[1] + jarak, jarak):
        for cx in range(0, ukuran[0] + jarak, jarak):
            j = jarak
            for ex, ey, rx, ry in [(0, -.25, .13, .22), (0, .25, .13, .22), (-.25, 0, .22, .13), (.25, 0, .22, .13)]:
                d.ellipse((cx + (ex - rx) * j, cy + (ey - ry) * j, cx + (ex + rx) * j, cy + (ey + ry) * j), outline=c, width=2)
            d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=warna + (min(255, alfa * 2),))
    return lap


def _bingkai_emas(lap, kotak, radius):
    d = ImageDraw.Draw(lap)
    x0, y0, x1, y1 = kotak
    d.rounded_rectangle(kotak, radius=radius, outline=EMAS + (180,), width=2)
    d.rounded_rectangle((x0 + 8, y0 + 8, x1 - 8, y1 - 8), radius=max(2, radius - 6), outline=EMAS + (90,), width=2)


def _gradasi_kelir(w, h):
    """Bidang kelir: krem terang di tengah seperti disinari blencong."""
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w * .5) / (w * .55)) ** 2 + ((yy - h * .42) / (h * .6)) ** 2)
    t = np.clip(r, 0, 1)[..., None]
    a, b = np.array([255, 247, 230]), np.array([231, 207, 163])
    return Image.fromarray((a * (1 - t) + b * t).astype(np.uint8)).convert('RGBA')


def kartu_unduhan(foto_bgr, tokoh, julukan, keyakinan, ambang, deskripsi, dialog):
    """Gambar PNG 1080x1350 bergaya Rupawara: bingkai sogan bermotif kawung, foto di bidang kelir, nama, keyakinan, kisah, dialog."""
    W, H = 1080, 1350
    im = Image.new('RGBA', (W, H), SOGAN + (255,))
    im.alpha_composite(_kawung((W, H), EMAS, 26))
    # panel krem dengan bingkai emas ganda
    panel = (28, 28, W - 28, H - 28)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(panel, radius=32, fill=KREM + (255,))
    _bingkai_emas(im, (40, 40, W - 40, H - 40), 24)
    X0, X1 = 72, W - 72
    lebar = X1 - X0
    # kepala: logo, nama aplikasi, tanggal
    logo = _logo(60)
    im.alpha_composite(logo, (X0, 66))
    d = ImageDraw.Draw(im)
    d.text((X0 + 76, 64), 'RUPAWARA', font=_huruf('CormorantGaramond_700Bold.ttf', 40), fill=TINTA)
    d.text((X0 + 78, 108), 'PENGENAL WAYANG', font=_huruf('PlusJakartaSans_500Medium.ttf', 15), fill=EMAS_TEKS)
    sekarang = datetime.now(WIB)
    waktu = f'{sekarang.day} {BULAN[sekarang.month - 1]} {sekarang.year} · {sekarang:%H.%M} WIB'
    f_kecil = _huruf('PlusJakartaSans_500Medium.ttf', 21)
    d.text((X1 - d.textlength(waktu, font=f_kecil), 84), waktu, font=f_kecil, fill=REDUP)
    # bidang kelir berisi foto pengunjung dengan kotak ornamen
    ky, kh = 152, 500
    kelir = _gradasi_kelir(lebar, kh)
    kelir.alpha_composite(_kawung((lebar, kh), EMAS_TEKS, 30, 80))
    foto = Image.fromarray(cv2.cvtColor(foto_bgr, cv2.COLOR_BGR2RGB))
    foto.thumbnail((lebar - 96, kh - 96))
    tf = Image.new('L', foto.size, 0)
    ImageDraw.Draw(tf).rounded_rectangle((0, 0, foto.width - 1, foto.height - 1), radius=14, fill=255)
    kelir.paste(foto, ((lebar - foto.width) // 2, (kh - foto.height) // 2), tf)
    _bingkai_emas(kelir, (16, 16, lebar - 16, kh - 16), 20)
    tk = Image.new('L', (lebar, kh), 0)
    ImageDraw.Draw(tk).rounded_rectangle((0, 0, lebar - 1, kh - 1), radius=28, fill=255)
    im.paste(kelir, (X0, ky), tk)
    d = ImageDraw.Draw(im)
    # nama, julukan, keyakinan
    y = ky + kh + 30
    d.text((X0, y), tokoh, font=_huruf('CormorantGaramond_700Bold.ttf', 70), fill=TINTA)
    if julukan:
        d.text((X0 + 2, y + 82), julukan, font=_huruf('PlusJakartaSans_700Bold.ttf', 23), fill=EMAS_TEKS)
    f_k, f_kb = _huruf('PlusJakartaSans_400Regular.ttf', 21), _huruf('PlusJakartaSans_700Bold.ttf', 21)
    nilai = f'{round(100 * keyakinan)}%'
    d.text((X1 - d.textlength(nilai, font=f_kb), y + 44), nilai, font=f_kb, fill=TINTA)
    d.text((X1 - d.textlength(nilai, font=f_kb) - 8 - d.textlength('Keyakinan', font=f_k), y + 44), 'Keyakinan', font=f_k, fill=REDUP)
    bx0, by = X1 - 240, y + 82
    d.rounded_rectangle((bx0, by, X1, by + 8), radius=4, fill=GARIS)
    isi = int(240 * min(keyakinan, 1))
    gr = np.linspace(0, 1, max(isi, 1))[None, :, None]
    batang = Image.fromarray((np.array(SOGAN2) * (1 - gr) + np.array(EMAS) * gr).astype(np.uint8).repeat(8, 0))
    tb = Image.new('L', batang.size, 0); ImageDraw.Draw(tb).rounded_rectangle((0, 0, batang.width - 1, 7), radius=4, fill=255)
    im.paste(batang, (bx0, by), tb)
    d = ImageDraw.Draw(im)
    y += 132
    # petikan dialog diukur dulu; sisa ruang untuk kisah (huruf mengecil bila kisah panjang)
    f_dlg = _huruf('CormorantGaramond_500Medium_Italic.ttf', 29)
    lebar_dlg = lebar - 56
    baris_dlg = _bungkus_rata(f'“{str(dialog).replace("*", "")}”', f_dlg, f_dlg, lebar_dlg, d)
    if len(baris_dlg) > 4:
        baris_dlg = baris_dlg[:4]
        k, m_, _ = baris_dlg[-1][-1]; k = k.rstrip('.,;”') + '…”'
        baris_dlg[-1][-1] = (k, m_, d.textlength(k, font=f_dlg))
    tinggi_dlg = 40 + 38 * len(baris_dlg)
    kaki = H - 28 - 84
    batas = kaki - tinggi_dlg - 24
    for uk in (23, 22, 21, 20):
        f_isi = _huruf('PlusJakartaSans_400Regular.ttf', uk); f_mir = _huruf('PlusJakartaSans_400Regular_Italic.ttf', uk)
        lh = round(uk * 1.6)
        semua = _bungkus_rata(deskripsi, f_isi, f_mir, lebar, d)
        if y + lh * len(semua) <= batas:
            break
    muat = max(1, (batas - y) // lh)
    if len(semua) > muat:
        semua = semua[:muat]
        k, m_, _ = semua[-1][-1]; k = k.rstrip('.,;') + '…'
        semua[-1][-1] = (k, m_, d.textlength(k, font=f_mir if m_ else f_isi))
    y = _tulis_rata(d, X0, y, semua, lebar, f_isi, f_mir, lh, (58, 43, 32))
    y += 22
    d.rounded_rectangle((X0, y, X1, y + tinggi_dlg), radius=20, fill=SOGAN)
    lap = _kawung((lebar, tinggi_dlg), EMAS, 22, 80)
    td = Image.new('L', (lebar, tinggi_dlg), 0); ImageDraw.Draw(td).rounded_rectangle((0, 0, lebar - 1, tinggi_dlg - 1), radius=20, fill=255)
    lap.putalpha(Image.fromarray(np.minimum(np.array(lap.split()[3]), np.array(td))))
    im.alpha_composite(lap, (X0, y))
    d = ImageDraw.Draw(im)
    _tulis_rata(d, X0 + 28, y + 18, baris_dlg, lebar_dlg, f_dlg, f_dlg, 38, KREM_TUA)
    # kaki kartu
    d.line((X0, kaki + 22, X1, kaki + 22), fill=GARIS, width=2)
    f_kaki = _huruf('PlusJakartaSans_400Regular.ttf', 19)
    d.text((X0, kaki + 40), 'Kotak emas menandai ornamen terkuat menurut model.', font=f_kaki, fill=REDUP)
    kanan = 'Ruang Pengenalan Wayang dan Ragam Atribut'
    d.text((X1 - d.textlength(kanan, font=f_kaki), kaki + 40), kanan, font=f_kaki, fill=REDUP)
    buf = BytesIO()
    im.convert('RGB').save(buf, format='PNG')
    return buf.getvalue()
