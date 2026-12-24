"""Pindai langsung: kamera membaca setiap gambar tanpa memotret. Hasil dikunci bila tokoh yang sama bertahan di atas ambang
selama DURASI_KUNCI detik, lalu halaman berganti ke tampilan hasil."""
import html
import math
import threading
import time

import aiortc.codecs.h264 as _h264
import aiortc.codecs.vpx as _vpx
from aiortc.codecs import CODECS as _CODECS
import av
import cv2
import streamlit as st
from streamlit_webrtc import VideoProcessorBase, WebRtcMode, webrtc_streamer

import inti
import ui
from ui import html_, label

DURASI_KUNCI = 2.0   # detik tokoh yang sama harus bertahan sebelum terkunci (aturan tampilan, bukan bagian evaluasi model)
JEDA_AWAL = 2.0      # detik setelah kamera menyala sebelum boleh mengunci, agar pengunjung sempat mengarahkan kamera
KOTAK_KEDALUWARSA = 1.0   # detik; kotak dari prediksi yang lebih lama dari ini tidak digambar lagi

# Kualitas video. Bawaan aiortc hanya 0,5 Mbps (gambar pecah, warna luntur), sedangkan bitrate yang dipaksa terlalu tinggi
# membuat video macet bila jaringan atau CPU laptop tidak sanggup. Dipilih rentang menengah yang tetap bisa turun otomatis.
for _kodek in (_vpx, _h264):
    _kodek.MIN_BITRATE, _kodek.DEFAULT_BITRATE, _kodek.MAX_BITRATE = 500_000, 1_500_000, 4_000_000
# Arah kamera HP -> server: Chrome diminta MULAI di bitrate yang cukup untuk gambar tajam, tanpa batas bawah paksa,
# sehingga tetap boleh turun saat jaringan melemah (lebih baik sedikit buram daripada macet). Satuan kbps.
for _k in _CODECS['video']:
    if _k.mimeType in ('video/VP8', 'video/H264'):
        _k.parameters.update({'x-google-start-bitrate': 1500, 'x-google-max-bitrate': 4000})
SISI_TAMPIL = 960   # sisi terpanjang video yang dikirim balik; cukup tajam di layar HP dan meringankan CPU laptop
# Kamera diminta 960x540: model hanya memakai 640 px dan tampilan 960 px, jadi resolusi lebih tinggi hanya menambah beban.
JEDA_MODEL = 0.2   # detik minimal antar-prediksi, agar CPU tetap lega untuk mengolah video
BINGKAI = 0.9      # sisi bingkai panduan = 90% sisi terpendek gambar kamera; hanya isi bingkai yang dibaca model


def bingkai_panduan(h, w):
    """Bingkai persegi di tengah gambar kamera (x0, y0, sisi). Persegi karena foto data latih berbentuk persegi, sehingga
    wayang di dalam bingkai tampil dengan ukuran dan proporsi yang mirip data latih, dan latar di luar bingkai tidak ikut dibaca."""
    s = round(min(h, w) * BINGKAI)
    return (w - s) // 2, (h - s) // 2, s


def potong_bingkai(img):
    x0, y0, s = bingkai_panduan(*img.shape[:2])
    return img[y0:y0 + s, x0:x0 + s]


def gambar_bingkai(img):
    """Area di luar bingkai panduan digelapkan dan sudut bingkai diberi garis emas, agar pengguna menaruh wayang di dalamnya."""
    h, w = img.shape[:2]
    x0, y0, s = bingkai_panduan(h, w)
    gelap = cv2.convertScaleAbs(img, alpha=0.4)
    gelap[y0:y0 + s, x0:x0 + s] = img[y0:y0 + s, x0:x0 + s]
    p, t = round(s * .1), max(2, round(s / 140))
    for (x, y, dx, dy) in [(x0, y0, 1, 1), (x0 + s, y0, -1, 1), (x0, y0 + s, 1, -1), (x0 + s, y0 + s, -1, -1)]:
        cv2.line(gelap, (x, y), (x + dx * p, y), inti.WARNA_KOTAK, t, cv2.LINE_AA)
        cv2.line(gelap, (x, y), (x, y + dy * p), inti.WARNA_KOTAK, t, cv2.LINE_AA)
    return gelap


class PemrosesLangsung(VideoProcessorBase):
    """Video dan model berjalan terpisah: recv() langsung mengembalikan gambar kamera (video tetap lancar dan tajam),
    sedangkan model membaca gambar terbaru di thread sendiri. Kotak yang digambar berasal dari prediksi terakhir."""

    def __init__(self):
        self.model = inti.muat_model()   # tiap sesi kamera memakai model sendiri karena berjalan di thread terpisah
        self.kunci = threading.Lock()
        self.kandidat, self.sejak, self.hasil = None, None, None
        self.mulai = None   # waktu gambar pertama diterima
        self.status = dict(tokoh=None, keyakinan=0.0, progres=0.0, bersiap=JEDA_AWAL)
        self.gambar_baru, self.kotak, self.waktu_kotak = None, [], 0.0
        self.ada_gambar, self.jalan = threading.Event(), True
        threading.Thread(target=self._baca_model, daemon=True).start()

    def _baca_model(self):
        while self.jalan:
            if not self.ada_gambar.wait(0.5):
                continue
            self.ada_gambar.clear()
            with self.kunci:
                img, selesai = self.gambar_baru, self.hasil is not None
            if img is None or selesai:
                continue
            awal = time.time()
            pred = inti.prediksi(self.model, potong_bingkai(img), ui.CFG)   # kotak hasil ternormalisasi terhadap isi bingkai
            sekarang = time.time()
            lolos = pred['keyakinan'] >= ui.AMBANG
            with self.kunci:
                bersiap = sekarang - self.mulai < JEDA_AWAL
                if bersiap:
                    self.kandidat, self.sejak, progres = None, None, 0.0
                elif lolos and pred['kelas'] == self.kandidat:
                    progres = min((sekarang - self.sejak) / DURASI_KUNCI, 1.0)
                elif lolos:
                    self.kandidat, self.sejak, progres = pred['kelas'], sekarang, 0.0
                else:
                    self.kandidat, self.sejak, progres = None, None, 0.0
                if progres >= 1.0:
                    self.hasil = pred
                self.kotak, self.waktu_kotak = (pred['kotak'] if lolos and not bersiap else []), sekarang
                self.status = dict(tokoh=pred['tokoh'] if lolos else None, keyakinan=pred['keyakinan'], progres=progres,
                                   bersiap=max(0.0, JEDA_AWAL - (sekarang - self.mulai)) if bersiap else 0.0)
            time.sleep(max(0.0, JEDA_MODEL - (time.time() - awal)))

    def recv(self, frame):
        img = frame.to_ndarray(format='bgr24')
        sekarang = time.time()
        with self.kunci:
            if self.mulai is None:
                self.mulai = sekarang
            self.gambar_baru = img
            selesai = self.hasil is not None
            kotak = self.kotak if sekarang - self.waktu_kotak < KOTAK_KEDALUWARSA else []
            sisa_bersiap = JEDA_AWAL - (sekarang - self.mulai)
        if not selesai:
            self.ada_gambar.set()
        # model membaca isi bingkai dari gambar asli; yang dikirim balik diperkecil ke SISI_TAMPIL agar video ringan dan lancar.
        tampil = gambar_bingkai(inti.resize_max(img, SISI_TAMPIL))
        if selesai:
            return av.VideoFrame.from_ndarray(tampil, format='bgr24')
        if kotak:   # koordinat kotak ternormalisasi 0-1 terhadap isi bingkai, jadi digambar di dalam bingkai
            x0, y0, s = bingkai_panduan(*tampil.shape[:2])
            tampil[y0:y0 + s, x0:x0 + s] = inti.gambar_kotak(tampil[y0:y0 + s, x0:x0 + s], kotak, ui.MAKS_KOTAK)
        if sisa_bersiap > 0:   # hitung mundur di atas video, karena di HP panel status berada di bawah kamera
            h, w = tampil.shape[:2]
            teks = f'Bersiap... {math.ceil(sisa_bersiap)}'
            skala = max(.7, w / 700)
            (tw, th), _ = cv2.getTextSize(teks, cv2.FONT_HERSHEY_SIMPLEX, skala, 2)
            x, y = (w - tw) // 2, round(h * .12) + th
            cv2.rectangle(tampil, (x - 16, y - th - 12), (x + tw + 16, y + 12), (17, 27, 43), -1)
            cv2.putText(tampil, teks, (x, y), cv2.FONT_HERSHEY_SIMPLEX, skala, (208, 231, 243), 2, cv2.LINE_AA)
        return av.VideoFrame.from_ndarray(tampil, format='bgr24')

    def on_ended(self):
        self.jalan = False


def konfigurasi_rtc():
    servers = [{'urls': ['stun:stun.l.google.com:19302']}]
    try:
        if 'turn' in st.secrets:   # opsional untuk jaringan seluler: isi di .streamlit/secrets.toml
            servers.append(dict(st.secrets['turn']))
    except Exception:
        pass
    return {'iceServers': servers}


hasil = st.session_state.get('hasil_langsung')
if hasil is not None:
    def pindai_lagi():
        st.session_state.pop('hasil_langsung', None)
        st.session_state['kamera_lanjut'] = True   # kamera langsung menyala lagi tanpa menekan Mulai kamera
        st.rerun()
    kunci = f"langsung_{st.session_state.get('nomor_kunci', 0)}"
    if hasil['keyakinan'] >= ui.AMBANG:
        ui.tampil_hasil(hasil, kunci, 'Pindai langsung', 'Pindai tokoh lain', pindai_lagi)
    else:
        ui.tampil_tolak(hasil, kunci, 'Pindai langsung', pindai_lagi)


def halaman_kamera():
    ui.judul_halaman('Beranda', 'Pindai langsung', 'Arahkan kamera ke wayang',
                     'Letakkan wayang di dalam bingkai emas. Hasil terkunci otomatis setelah tokoh yang sama terlihat sekitar dua detik.')
    kiri, kanan = st.columns([1.6, 1], gap='large')
    with kiri, st.container(key='kamera'):
        ctx = webrtc_streamer(
            key='kamera-wayang', mode=WebRtcMode.SENDRECV, video_processor_factory=PemrosesLangsung, async_processing=True,
            rtc_configuration=konfigurasi_rtc(), desired_playing_state=True if st.session_state.pop('kamera_lanjut', False) else None,
            media_stream_constraints={'video': {'facingMode': {'ideal': 'environment'}, 'width': {'ideal': 960}, 'height': {'ideal': 540},
                                                'frameRate': {'ideal': 15, 'max': 20}, 'advanced': [{'focusMode': 'continuous'}]}, 'audio': False},
            video_html_attrs={'style': {'width': '100%', 'borderRadius': '24px', 'background': '#2B1B11'}, 'controls': False,
                              'autoPlay': True, 'muted': True},
            translations={'start': 'Mulai kamera', 'stop': 'Hentikan kamera', 'select_device': 'Pilih kamera', 'media_api_not_available':
                          'Kamera tidak tersedia. Buka lewat https atau localhost.', 'device_ask_permission': 'Izinkan akses kamera.',
                          'device_not_available': 'Kamera tidak ditemukan.', 'device_access_denied': 'Akses kamera ditolak.'})
    with kanan:
        panel_status(ctx)
        with st.container(key='alih', horizontal=True, vertical_alignment='center', gap='small'):
            html_("<span class='r-kecil'>Lebih mudah dengan foto?</span>")
            st.page_link(ui.HALAMAN['unggah'], label='Unggah foto')


@st.fragment(run_every=0.4)
def panel_status(ctx):
    proc = ctx.video_processor if ctx.state.playing else None
    if proc is None:
        html_(f"<div class='r-panel'>{label('Sebelum mulai')}<h2>Tiga hal kecil agar cepat dikenali</h2>{ui.daftar(ui.TIPS_KAMERA)}"
              "<p class='r-kecil'>Tekan <b>MULAI KAMERA</b>, lalu izinkan browser mengakses kamera. Kamera hanya membaca gambar secara langsung; "
              "tidak ada foto yang diambil atau disimpan.</p></div>")
        return
    with proc.kunci:
        terkunci, status = proc.hasil, dict(proc.status)
    if terkunci is not None:
        st.session_state['hasil_langsung'] = terkunci
        st.session_state['nomor_kunci'] = st.session_state.get('nomor_kunci', 0) + 1
        st.rerun(scope='app')
    if status['bersiap'] > 0:
        html_(f"<div class='r-panel'>{label('Bersiap')}<h2>Arahkan kamera ke wayang…</h2>"
              f"<p class='r-kecil'>Pemindaian dimulai dalam {math.ceil(status['bersiap'])} detik. Pastikan seluruh wayang masuk ke dalam bingkai emas.</p>"
              f"{ui.daftar(ui.TIPS_KAMERA)}</div>")
        return
    if status['tokoh']:
        sisa = max(0.0, DURASI_KUNCI * (1 - status['progres']))
        html_(f"<div class='r-panel'>{label('Sedang memindai')}<h2>Mengenali {html.escape(status['tokoh'])}…</h2>"
              f"<div style='display:flex;flex-direction:column;gap:8px'><div class='r-prog'><div style='width:{100 * status['progres']:.0f}%'></div></div>"
              f"<div class='r-kecil' style='display:flex;justify-content:space-between'><span>Tahan stabil, hasil segera terkunci</span>"
              f"<b style='color:{ui.TINTA}'>{sisa:.1f} dtk</b></div></div>"
              f"<div class='r-deteksi'><span class='lbl'>Terdeteksi sekarang</span><div class='nm'><b>{html.escape(status['tokoh'])}</b>"
              f"<b style='font-family:inherit;font-size:15px'>{ui.persen(status['keyakinan'])}</b></div><span class='r-kecil' style='font-size:12px'>"
              f"Nama ditampilkan bila keyakinan di atas {ui.persen(ui.AMBANG)} selama sekitar dua detik.</span></div>{ui.daftar(ui.TIPS_KAMERA)}</div>")
    else:
        html_(f"<div class='r-panel'>{label('Sedang memindai')}<h2>Mencari wayang…</h2><div class='r-prog'><div style='width:0'></div></div>"
              f"<p class='r-kecil'>Belum ada tokoh yang cukup yakin dikenali. Coba langkah berikut.</p>{ui.daftar(ui.TIPS_KAMERA)}</div>")


if hasil is None:
    halaman_kamera()
