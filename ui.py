"""Bagian tampilan bersama Rupawara: sumber daya model, gaya (CSS), dan komponen yang dipakai di semua halaman.
Tampilan mengikuti mockup "Rupawara · Desain lengkap": sogan dan emas prada, motif kawung samar, gunungan sebagai logo."""
import base64
import html
import re
import threading
import urllib.parse

import streamlit as st

import inti

NAMA = 'Rupawara'
KEPANJANGAN = 'Ruang Pengenalan Wayang dan Ragam Atribut'
AKSARA = 'ꦫꦸꦥꦮꦫ'   # "Rupawara" dalam aksara Jawa; sebaiknya diperiksa penutur yang paham aksara Jawa
MAKS_KOTAK = 5         # jumlah kotak ornamen terkuat yang digambar secara bawaan
JULUKAN = {'Arjuna': 'Panengah Pandawa', 'Bima': 'Wrekudara, Pandawa Kedua', 'Gatot Kaca': 'Satria Pringgadani',
           'Semar': 'Pamong para Satria', 'Suryaputra': 'Adipati Awangga'}
BERKAS_FOTO = {'Arjuna': 'arjuna', 'Bima': 'bima', 'Gatot Kaca': 'gatotkaca', 'Semar': 'semar', 'Suryaputra': 'suryaputra'}
HALAMAN = {}           # diisi app.py: beranda, pindai, unggah (objek st.Page)

# warna
SOGAN, SOGAN2, EMAS, EMAS_MUDA, EMAS_TEKS = '#2B1B11', '#3A2617', '#C9973F', '#E2B866', '#8A6220'
KREM, PERMUKAAN, KREM_TUA, TINTA, REDUP, GARIS = '#F7F1E6', '#FFFDF8', '#F3E7D0', '#22160E', '#6E5C4C', '#E6DAC6'
SERIF = "'Cormorant Garamond',Georgia,serif"


# ------------------------------------------------------------------ sumber daya (dimuat sekali untuk semua pengunjung)
@st.cache_resource
def sumber():
    cfg, info = inti.muat_konfigurasi()
    return cfg, info, inti.muat_model(), inti.EigenCAM(cfg)


@st.cache_resource
def kunci_model():
    return threading.Lock()   # model YOLO tidak aman dipakai dua permintaan sekaligus; unggahan banyak pengunjung antre di sini


CFG, INFO, MODEL, CAM = sumber()
AMBANG = float(CFG['ambang'])


@st.cache_data
def data_gambar(nama):
    jalur = inti.ASET / nama
    jenis = 'png' if nama.endswith('.png') else 'webp'
    return f'data:image/{jenis};base64,' + base64.b64encode(jalur.read_bytes()).decode()


def foto_tokoh(tokoh):
    return data_gambar(BERKAS_FOTO[tokoh] + '.webp')


def julukan(tokoh):
    if 'julukan' in INFO.columns and str(INFO.loc[tokoh, 'julukan']).strip() not in ('', 'nan'):
        return str(INFO.loc[tokoh, 'julukan'])
    return JULUKAN.get(tokoh, '')


def teks(x):
    """Teks dari CSV aman untuk HTML; bagian yang diapit *bintang* ditampilkan miring."""
    return re.sub(r'\*([^*]+)\*', r'<i>\1</i>', html.escape(str(x)))


def polos(x):
    return html.escape(str(x).replace('*', ''))


def persen(x):
    return f'{round(100 * x)}%'


# ------------------------------------------------------------------ ornamen (SVG)
_GUNUNGAN = ('<path d="M50 3C62 20 80 42 88 68C93 86 88 102 76 112L76 122H24V112C12 102 7 86 12 68C20 42 38 20 50 3Z" fill="{f}"/>'
             '<path d="M50 30V118M50 58L36 46M50 58L64 46M50 80L32 66M50 80L68 66M50 100L30 88M50 100L70 88" stroke="{s}" stroke-width="3.2" '
             'stroke-linecap="round" fill="none"/><rect x="18" y="122" width="64" height="7" rx="2" fill="{f}"/>'
             '<rect x="10" y="131" width="80" height="6" rx="2" fill="{f}"/>')


def gunungan(lebar, isi=EMAS, garis=SOGAN, gaya=''):
    return (f'<svg aria-hidden="true" width="{lebar}" height="{round(lebar * 1.4)}" viewBox="0 0 100 140" style="{gaya}">'
            + _GUNUNGAN.format(f=isi, s=garis) + '</svg>')


def logo(ukuran=38, gelap=False, kata=True, aksara=True):
    kotak = (f"<span class='r-logo-kotak' style='width:{ukuran}px;height:{ukuran}px;border-radius:{round(ukuran * .28)}px;"
             f"background:{EMAS if gelap else SOGAN}'>{gunungan(round(ukuran * .5), SOGAN if gelap else EMAS, EMAS if gelap else SOGAN)}</span>")
    if not kata:
        return kotak
    w = (f"<span class='r-logo-kata'><b style='font-size:{round(ukuran * .62)}px;color:{KREM_TUA if gelap else TINTA}'>RUPAWARA</b>"
         f"<small style='color:{EMAS_MUDA if gelap else EMAS_TEKS}'>Pengenal wayang</small></span>")
    a = (f"<span lang='jv' class='r-aksara' style='color:{EMAS_MUDA if gelap else EMAS_TEKS}'>{AKSARA}</span>" if aksara else '')
    return f"<span class='r-logo'>{kotak}{w}{a}</span>"


def _svg_uri(svg):
    return 'url("data:image/svg+xml,' + urllib.parse.quote(svg) + '")'


def pola_kawung(warna, alfa, jarak=44):
    j = jarak
    el = ''.join(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/>' for cx, cy, rx, ry in
                 [(j / 2, j * .25, j * .13, j * .22), (j / 2, j * .75, j * .13, j * .22), (j * .25, j / 2, j * .22, j * .13), (j * .75, j / 2, j * .22, j * .13)])
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{j}" height="{j}"><g fill="none" stroke="{warna}" stroke-width="1" opacity="{alfa}">{el}</g>'
           f'<circle cx="{j / 2}" cy="{j / 2}" r="1.6" fill="{warna}" opacity="{min(1, alfa * 1.6):.2f}"/>'
           f'<circle cx="0" cy="0" r="1.6" fill="{warna}" opacity="{min(1, alfa * 1.6):.2f}"/></svg>')
    return _svg_uri(svg)


def pola_parang(warna='#C9973F', h=14):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{h * 1.4}" height="{h}"><path d="M0 {h} C{h * .35} {h * .65} {h * .45} {h * .35} {h * .7} {h * .5} '
           f'C{h * .95} {h * .65} {h * 1.05} {h * .35} {h * 1.4} 0" stroke="{warna}" stroke-width="1.4" fill="none" opacity=".85"/>'
           f'<circle cx="{h * .7}" cy="{h * .5}" r="{h * .09:.1f}" fill="{warna}" opacity=".85"/></svg>')
    return _svg_uri(svg)


def wajik(warna=EMAS):
    return (f'<svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14"><path d="M7 0L14 7L7 14L0 7Z" fill="none" stroke="{warna}" stroke-width="1.4"/>'
            f'<path d="M7 4L10 7L7 10L4 7Z" fill="{warna}"/></svg>')


def label(t, gelap=False, redup=False):
    warna = EMAS_MUDA if gelap else (REDUP if redup else EMAS_TEKS)
    return f"<span class='r-label' style='color:{warna}'>{wajik()}{html.escape(t)}</span>"


def ikon(path, ukuran=18, warna='currentColor', tebal=1.8):
    return (f'<svg aria-hidden="true" width="{ukuran}" height="{ukuran}" viewBox="0 0 24 24" fill="none" stroke="{warna}" '
            f'stroke-width="{tebal}" stroke-linecap="round" stroke-linejoin="round">{path}</svg>')


I_KAMERA = '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>'
I_GAMBAR = '<rect x="4" y="5" width="16" height="14" rx="2.5"/><path d="M4 16l5-5 4 4 2-2 5 5"/>'
I_BINGKAI = '<path d="M4 9V5h4M20 9V5h-4M4 15v4h4M20 15v4h-4"/>'
I_CAHAYA = '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>'
I_PONSEL = '<rect x="7" y="3" width="10" height="18" rx="2.5"/><path d="M11 18h2"/>'
I_MATA = '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'
I_BUKU = '<path d="M4 5h6a2 2 0 0 1 2 2v12a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v12a2 2 0 0 1 2-2h6z"/>'
I_PINDAI = '<path d="M4 9V5h4M20 9V5h-4M4 15v4h4M20 15v4h-4M7 12h10"/>'
I_WAYANG = '<path d="M12 3c2 3 5 6 5 10a5 5 0 0 1-10 0c0-4 3-7 5-10z"/><path d="M12 9v12"/>'
I_LAYAR = '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4M5 6l14 8"/>'
I_PANAH = '<path d="M5 12h14M13 6l6 6-6 6"/>'

TIPS_KAMERA = [(I_BINGKAI, 'Dekatkan hingga wayang memenuhi bingkai emas'), (I_CAHAYA, 'Pastikan cahaya cukup dan tidak silau'),
               (I_PONSEL, 'Tahan kamera tetap stabil')]
TIPS_FOTO = [(I_BINGKAI, 'Wayang terlihat utuh dan memenuhi foto'), (I_CAHAYA, 'Cahaya cukup, tidak silau'),
             (I_KAMERA, 'Foto langsung, bukan tangkapan layar')]


def daftar(butir):
    return "<div class='r-daftar'>" + ''.join(f"<div><span>{ikon(p, 17)}</span>{html.escape(t)}</div>" for p, t in butir) + '</div>'


def html_(isi):
    st.markdown(isi, unsafe_allow_html=True)


# ------------------------------------------------------------------ gaya
def pasang_gaya():
    kawung_gelap, kawung_terang = pola_kawung(EMAS, .09), pola_kawung(EMAS_TEKS, .12, 40)
    parang = pola_parang()
    css = f"""
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=Noto+Sans+Javanese:wght@400;600&display=swap" rel="stylesheet">
<style>
:root {{--tepi:max(32px, 5vw); --sogan:{SOGAN};--sogan2:{SOGAN2};--emas:{EMAS};--emasm:{EMAS_MUDA};--emast:{EMAS_TEKS};--krem:{KREM};--permukaan:{PERMUKAAN};
--kremt:{KREM_TUA};--tinta:{TINTA};--redup:{REDUP};--garis:{GARIS};--serif:{SERIF};--kawung-gelap:{kawung_gelap};--kawung-terang:{kawung_terang};--parang:{parang};}}
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stSidebarCollapsedControl"] {{display:none !important;}}
[data-testid="stMain"] {{overflow-x:hidden;}}
[data-testid="stMainBlockContainer"] {{max-width:none !important; padding:0 var(--tepi) 0 !important;}}
.stMarkdown p {{margin:0;}}
[data-testid="stHeaderActionElements"] {{display:none !important;}}
h1, h2, h3 {{font-family:var(--serif) !important; font-weight:700 !important; letter-spacing:0 !important;}}
.r-logo {{display:flex; align-items:center; gap:10px; text-decoration:none;}}
.r-logo-kotak {{display:flex; align-items:center; justify-content:center; flex:none; box-shadow:inset 0 0 0 1px rgba(201,151,63,.55);}}
.r-logo-kata {{display:flex; flex-direction:column; line-height:1;}}
.r-logo-kata b {{font-family:var(--serif); font-weight:700; letter-spacing:1.5px;}}
.r-logo-kata small {{font-size:9px; letter-spacing:1.2px; text-transform:uppercase; margin-top:3px; font-weight:600;}}
.r-aksara {{font-family:'Noto Sans Javanese',serif; font-size:13px; padding-left:12px; border-left:1px solid var(--emas); line-height:1.6;}}
.r-label {{display:flex; align-items:center; gap:10px; font-size:12px; font-weight:700; letter-spacing:1.6px; text-transform:uppercase;}}
.r-daftar > div {{display:flex; align-items:center; gap:14px; padding:13px 0; border-top:1px solid var(--garis); font-size:14px;}}
.r-daftar > div > span {{width:34px; height:34px; flex:none; border-radius:17px; background:var(--permukaan); border:1px solid var(--garis);
  display:flex; align-items:center; justify-content:center; color:var(--emast);}}
.r-kecil {{font-size:13px; line-height:1.6; color:var(--redup);}}
.r-kecil a, .r-tautan {{color:var(--emast) !important; font-weight:600; text-decoration:underline;}}
/* ---------- kepala ---------- */
div:has(> .st-key-kepala) {{position:sticky; top:0; z-index:50;}}
.st-key-kepala {{flex:none !important; margin:0 calc(50% - 50vw) 0 !important; width:100vw !important; max-width:none !important; box-sizing:border-box !important; padding:0 var(--tepi) !important; height:76px !important; background:var(--krem) !important; border-bottom:1px solid var(--garis) !important; flex-wrap:nowrap !important;}}
[data-testid="stElementContainer"]:has(> div > [data-testid="stMarkdownContainer"] > style), [data-testid="stElementContainer"]:has(style) {{display:none !important;}}
div:has(> .st-key-menu) {{margin-left:auto !important; flex:none !important; width:auto !important;}}
.st-key-menu > div, .st-key-menu > div > div, .st-key-menu [data-testid="stElementContainer"] {{width:auto !important; flex:none !important; min-width:0 !important;}}
.st-key-menu {{align-items:center !important; margin-left:auto !important; width:auto !important; flex:none !important; gap:4px !important;}}
.st-key-menu [data-testid="stPageLink"] a, .st-key-menu a.r-menu {{height:40px; padding:0 16px !important; border-radius:20px; display:flex; align-items:center;
  background:transparent; margin:0 !important;}}
.st-key-menu [data-testid="stPageLink"] a p, .st-key-menu a.r-menu {{font-size:14px !important; font-weight:500; color:var(--tinta) !important; text-decoration:none;}}
.st-key-menu [data-testid="stPageLink"] a:hover {{background:var(--kremt);}}
.st-key-menu [class*="-aktif"] [data-testid="stPageLink"] a {{background:var(--sogan);}}
.st-key-menu [class*="-aktif"] [data-testid="stPageLink"] a p {{color:var(--kremt) !important; font-weight:700;}}
.st-key-menu a[data-testid="stPageLink-NavLink"] > span:first-child:has([data-testid="stIconMaterial"]) {{display:none !important;}}
.st-key-menu [data-testid="stMarkdownContainer"], .st-key-menu .stMarkdown:has(.r-menu), .st-key-menu [data-testid="stElementContainer"]:has(.r-menu) {{height:40px !important; display:flex; align-items:center;}}
.st-key-menu [data-testid="stMarkdownContainer"] p {{margin:0 !important; display:flex; align-items:center; height:40px;}}
.st-key-menu .stMarkdown:has(.r-menu) > div {{height:40px !important; align-items:center;}}
.st-key-menu [data-testid="stMarkdownContainer"]:has(.r-menu) {{margin-bottom:0 !important;}}
div:has(> .st-key-gelap-hero), div:has(> .st-key-gelap-kaki), div:has(> .st-key-tanya) {{margin-top:-16px;}}
/* ---------- bilah bawah (ponsel) ---------- */
.st-key-bilahbawah {{display:none !important;}}
/* ---------- tombol ---------- */
.stButton button, .stDownloadButton button, [data-testid="stPageLink"] a {{transition:background .2s;}}
.stButton button, .stDownloadButton button {{min-height:52px; border-radius:26px; padding:0 22px; font-weight:600; font-size:15px; white-space:nowrap;}}
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {{box-shadow:inset 0 0 0 1px rgba(201,151,63,.45); color:var(--kremt);}}
.stButton button[kind="secondary"], .stDownloadButton button[kind="secondary"] {{background:var(--permukaan);}}
[class*="st-key-cta-"] [data-testid="stPageLink"] a {{height:52px; padding:0 22px !important; border-radius:26px; display:flex; align-items:center; justify-content:center; gap:8px; margin:0 !important;}}
[class*="st-key-cta-"] [data-testid="stPageLink"] a p {{font-size:15px !important; font-weight:600;}}
[class*="st-key-cta-emas"] [data-testid="stPageLink"] a {{background:var(--emas);}}
[class*="st-key-cta-emas"] [data-testid="stPageLink"] a :is(p, span) {{color:var(--sogan) !important;}}
[class*="st-key-cta-emas"] [data-testid="stPageLink"] a:hover {{background:var(--emasm);}}
[class*="st-key-cta-garis"] [data-testid="stPageLink"] a {{border:1px solid rgba(201,151,63,.6);}}
[class*="st-key-cta-garis"] [data-testid="stPageLink"] a :is(p, span) {{color:var(--kremt) !important;}}
[class*="st-key-cta-garis"] [data-testid="stPageLink"] a:hover {{background:rgba(255,255,255,.06);}}
/* ---------- bagian gelap selebar layar ---------- */
.r-gelap, [class*="st-key-gelap"] {{margin-left:calc(50% - 50vw) !important; margin-right:calc(50% - 50vw) !important; width:100vw !important; max-width:none !important;
  box-sizing:border-box; background-color:var(--sogan); background-image:var(--kawung-gelap); color:var(--kremt);}}
[data-testid="stElementContainer"]:has(.r-parang) {{margin-top:-16px;}}
.r-parang {{height:14px; margin:0 calc(50% - 50vw); background:var(--sogan2) var(--parang) repeat-x;}}
.st-key-gelap-hero {{padding:80px var(--tepi) 0 !important;}}
.st-key-gelap-hero [data-testid="stHorizontalBlock"] {{align-items:flex-end;}}
.r-hero-teks {{display:flex; flex-direction:column; gap:24px; padding-bottom:4px;}}
.r-hero-teks h1 {{font-size:84px !important; line-height:.95 !important; color:var(--kremt) !important; margin:0 !important; padding:0 !important;}}
.r-hero-teks p {{font-size:18px; line-height:1.65; color:#D8C7A8; max-width:500px;}}
.st-key-hero-tombol {{padding-bottom:88px; margin-top:16px; gap:12px !important;}}
.r-hero-gambar {{position:relative; display:flex; justify-content:center; align-items:flex-end; height:560px;}}
.r-hero-gambar::before {{content:""; position:absolute; left:50%; top:40px; transform:translateX(-50%); width:440px; height:440px; border-radius:50%;
  background:radial-gradient(circle, rgba(226,184,102,.28), rgba(226,184,102,0) 70%); border:1px solid rgba(201,151,63,.45);}}
.r-hero-gambar img {{position:relative; width:520px; max-width:100%; margin-bottom:-6px;}}
/* ---------- bab ---------- */
.st-key-gulir {{position:absolute !important; width:0 !important; height:0 !important; overflow:hidden !important;}}
#tatacara {{scroll-margin-top:90px;}}
.r-jeda {{height:96px;}}
.st-key-tanya h2 {{text-wrap:nowrap;}}
.r-bagian {{padding:96px 0; display:flex; flex-direction:column; gap:40px;}}
.r-terang {{margin:0 calc(50% - 50vw); padding-left:var(--tepi); padding-right:var(--tepi); background:var(--permukaan);
  border-top:1px solid var(--garis); border-bottom:1px solid var(--garis);}}
.r-dua {{display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:48px; align-items:end;}}
.r-bab {{display:flex; flex-direction:column; gap:14px;}}
.r-bab-no {{display:flex; align-items:baseline; gap:12px; font-family:var(--serif); font-size:20px; font-weight:600; color:var(--emast);}}
.r-bab-no i {{font-weight:600;}}
.r-bab-no .garis {{width:28px; height:1px; background:var(--emas); align-self:center;}}
.r-bab-no .jv {{font-family:'Noto Sans Javanese',serif; font-size:15px; opacity:.75;}}
.r-bab h2 {{font-size:clamp(38px, 3.4vw, 56px) !important; line-height:1 !important; margin:0 !important; padding:0 !important; color:var(--tinta);}}
.r-lead {{font-size:16px; line-height:1.7; color:var(--redup);}}
.r-pilar {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:20px;}}
.r-pilar > div {{display:flex; flex-direction:column; gap:14px; padding:28px; background:var(--permukaan); border:1px solid var(--garis); border-radius:22px;}}
.r-pilar .ic {{width:52px; height:52px; border-radius:26px; border:1px solid var(--emas); color:var(--emast); display:flex; align-items:center; justify-content:center;}}
.r-pilar > div > div {{display:flex; flex-direction:column; gap:10px;}}
.r-pilar b {{font-family:var(--serif); font-size:28px; line-height:1;}}
.r-pilar span {{font-size:15px; line-height:1.6; color:var(--redup);}}
/* pintu masuk: kartu dengan tautan halaman tak terlihat yang menutupi seluruh kartu */
.st-key-pintu {{gap:12px !important;}}
[class*="st-key-pintu-"] {{position:relative;}}
[class*="st-key-pintu-"] [data-testid="stElementContainer"]:has([data-testid="stPageLink"]) {{position:absolute !important; inset:0 !important; z-index:2; width:auto !important; height:auto !important; margin:0 !important;}}
[class*="st-key-pintu-"] [data-testid="stPageLink"], [class*="st-key-pintu-"] [data-testid="stPageLink"] > div {{width:100% !important; height:100% !important;}}
[class*="st-key-pintu-"] [data-testid="stPageLink"] a {{display:block !important; width:100% !important; height:100% !important; opacity:0; margin:0 !important; cursor:pointer;}}
[class*="st-key-pintu-"] {{gap:0 !important;}}
.r-pintu {{position:relative; overflow:hidden; border-radius:22px; padding:22px; display:flex; align-items:center; gap:16px; border:1px solid var(--garis);
  background:var(--permukaan); color:var(--tinta); transition:transform .25s;}}
[class*="st-key-pintu-"]:hover .r-pintu {{transform:translateY(-3px);}}
.r-pintu.gelap {{background:var(--sogan) var(--kawung-gelap); border-color:var(--sogan); color:var(--kremt);}}
.r-pintu .ic {{width:56px; height:56px; flex:none; border-radius:50%; background:var(--sogan); color:var(--emasm); display:flex; align-items:center; justify-content:center;}}
.r-pintu.gelap .ic {{background:var(--emas); color:var(--sogan);}}
.r-pintu .t {{flex:1; display:flex; flex-direction:column; gap:3px;}}
.r-pintu .t b {{font-size:18px;}}
.r-pintu .t span {{font-size:13px; color:var(--redup);}}
.r-pintu.gelap .t span {{color:#D8C7A8;}}
.r-pintu .pnh {{color:var(--emast);}} .r-pintu.gelap .pnh {{color:var(--emasm);}}
.r-langkah {{display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:16px;}}
.r-langkah > div {{display:flex; flex-direction:column; gap:12px; padding:22px 18px; background:var(--krem); border:1px solid var(--garis); border-radius:20px;}}
.r-langkah .atas {{display:flex; align-items:center; justify-content:space-between;}}
.r-langkah .ic {{width:48px; height:48px; border-radius:24px; background:var(--sogan); color:var(--emasm); display:flex; align-items:center; justify-content:center;}}
.r-langkah .no {{font-family:var(--serif); font-size:34px; font-weight:700; color:var(--garis); line-height:1;}}
.r-langkah > div > div:last-child {{display:flex; flex-direction:column; gap:8px;}}
.r-langkah b {{font-size:16px;}} .r-langkah span.d {{font-size:13.5px; line-height:1.6; color:var(--redup);}}
.r-langkah small {{display:none;}}
.r-hindari {{border-radius:20px; background:var(--sogan) var(--kawung-gelap); color:#E8DAC0; padding:22px 26px; display:flex; align-items:center; gap:28px;}}
.r-hindari > span {{display:flex; align-items:center; gap:10px; font-size:14px; line-height:1.45;}}
.r-hindari > span:first-child {{flex:none;}}
.r-koleksi {{display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:20px;}}
.r-tokoh {{display:flex; flex-direction:column; background:var(--permukaan); border:1px solid var(--garis); border-radius:22px; overflow:hidden; transition:transform .3s;}}
.r-tokoh:hover {{transform:translateY(-4px);}}
.r-tokoh .pic {{position:relative; height:250px; background:var(--kawung-terang), radial-gradient(60% 60% at 50% 45%, #FFF7E6, #F1E0BE);}}
.r-tokoh .pic img {{position:absolute; left:10%; top:22px; width:80%; height:calc(100% - 34px); object-fit:contain; object-position:50% 100%;
  filter:drop-shadow(0 8px 10px rgba(43,27,17,.22));}}
.r-tokoh .pic span {{position:absolute; left:14px; top:12px; font-family:var(--serif); font-size:16px; font-weight:600; color:var(--emast);}}
.r-tokoh .pr {{height:8px; background:var(--sogan) var(--parang); background-size:11px 8px;}}
.r-tokoh .isi {{padding:14px 16px 18px; display:flex; flex-direction:column; gap:3px;}}
.r-tokoh .isi b {{font-family:var(--serif); font-size:26px; line-height:1;}}
.r-tokoh .isi em {{font-style:normal; font-size:12px; color:var(--emast); font-weight:600;}}
.r-tokoh .isi span {{margin-top:6px; font-size:13px; line-height:1.55; color:var(--redup); display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;}}
.r-pahami {{display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.1fr); gap:64px; align-items:center;}}
.r-pahami .gb {{position:relative; display:flex; justify-content:center;}}
.r-pahami .gb::before {{content:""; position:absolute; inset:6%; border-radius:50%; border:1px solid var(--garis);}}
.r-pahami .gb img {{position:relative; width:460px; max-width:100%;}}
.r-pahami .baris {{display:grid; grid-template-columns:180px minmax(0,1fr); gap:24px; padding:20px 0; border-top:1px solid var(--garis);}}
.r-pahami .baris b {{font-family:var(--serif); font-size:24px;}} .r-pahami .baris span {{font-size:15px; line-height:1.65; color:var(--redup);}}
/* tanya jawab: st.expander */
.st-key-tanya {{display:grid !important; grid-template-columns:minmax(0,1.15fr) minmax(0,1.6fr) !important; gap:64px !important; padding:96px var(--tepi) !important; margin:0 calc(50% - 50vw) !important; width:100vw !important; max-width:none !important; box-sizing:border-box !important; background:var(--permukaan) !important; border-top:1px solid var(--garis) !important;}}
.st-key-tanya-isi {{gap:12px !important;}}
.st-key-tanya-isi [data-testid="stExpander"] details {{border:1px solid var(--garis); border-radius:16px; background:var(--krem);}}
.st-key-tanya-isi [data-testid="stExpander"] summary {{padding:18px 20px;}}
.st-key-tanya-isi [data-testid="stExpander"] summary p {{font-size:17px; font-weight:600;}}
.st-key-tanya-isi [data-testid="stExpander"] summary svg, .st-key-tanya-isi [data-testid="stExpander"] summary [data-testid="stIconMaterial"] {{color:var(--emast);}}
.st-key-tanya-isi [data-testid="stExpanderDetails"] p {{font-size:15px; line-height:1.65; color:var(--redup);}}
/* kaki */
.st-key-gelap-kaki {{padding:72px var(--tepi) 44px !important; margin-bottom:-80px !important; align-items:center; text-align:center; gap:16px !important;}}
[data-testid="stMain"] {{overflow-y:auto;}} [data-testid="stMainBlockContainer"] {{padding-bottom:48px !important;}}
.st-key-kaki-tombol {{justify-content:center; gap:10px !important;}}
div:has(> .st-key-kaki-tombol) {{margin-top:26px !important;}}
.r-kaki-ajak {{text-align:center; font-family:var(--serif); font-style:italic; font-size:22px; color:var(--emasm);}}
.r-kaki {{text-align:center;}}
.r-kaki p {{max-width:460px; margin:16px auto 0; font-size:14px; line-height:1.6; color:#D8C7A8; text-wrap:balance;}}
.r-kaki .hak {{margin-top:28px; padding-top:20px; border-top:1px solid rgba(201,151,63,.3); font-size:12px; color:#B9A58A;}}
.r-kaki .r-logo {{justify-content:center; margin-top:36px;}}
/* ---------- halaman kerja ---------- */
.r-jejak {{display:flex; align-items:center; gap:8px; font-size:13px; color:var(--redup); margin:28px 0 0;}}
.r-jejak b {{color:var(--tinta); font-weight:600;}}
.r-judul {{display:flex; flex-direction:column; gap:10px; margin:24px 0 8px;}}
.r-judul h1 {{font-size:52px !important; line-height:1 !important; margin:0 !important; padding:0 !important;}}
.r-judul p {{font-size:16px; line-height:1.6; color:var(--redup); max-width:560px;}}
.r-panel {{display:flex; flex-direction:column; gap:18px; padding-top:4px;}}
.r-panel h2 {{font-size:34px !important; line-height:1.05 !important; margin:0 !important; padding:0 !important;}}
.r-chip {{display:inline-flex; align-items:center; gap:8px; height:32px; padding:0 14px; border-radius:16px; background:var(--sogan); color:var(--kremt);
  font-size:12px; font-weight:600; margin-bottom:10px;}}
.r-chip i {{width:7px; height:7px; border-radius:4px; background:#FF6B5E;}}
.r-prog {{height:5px; border-radius:3px; background:var(--garis); overflow:hidden;}}
.r-prog > div {{height:100%; background:linear-gradient(90deg, var(--sogan2), var(--emas));}}
.r-deteksi {{display:flex; flex-direction:column; gap:10px; padding:16px; border-radius:16px; background:var(--permukaan); border:1px solid var(--garis);}}
.r-deteksi .lbl {{font-size:12px; font-weight:700; color:var(--redup); letter-spacing:1px; text-transform:uppercase;}}
.r-deteksi .nm {{display:flex; justify-content:space-between; align-items:baseline;}}
.r-deteksi .nm b {{font-family:var(--serif); font-size:26px;}}
/* kamera streamlit-webrtc: komponen bawaan dalam iframe, hanya bingkainya yang dapat diatur */
.st-key-kamera iframe {{background:transparent;}}
/* unggah: st.file_uploader bawaan, diberi judul dan warna Rupawara */
.st-key-unggah section[data-testid="stFileUploaderDropzone"] {{min-height:440px; border:1.5px dashed var(--emas); border-radius:24px; background:var(--permukaan) var(--kawung-terang);
  flex-direction:column !important; justify-content:center !important; align-items:center !important; text-align:center; gap:16px; padding:32px;}}
.st-key-unggah [data-testid="stFileUploaderDropzone"] > * {{flex:none !important;}}
.st-key-unggah [data-testid="stFileUploaderDropzone"]::before {{content:"Pilih foto wayang"; font-family:var(--serif); font-size:28px; font-weight:700; color:var(--tinta);}}
.st-key-unggah [data-testid="stFileUploaderDropzoneInstructions"] {{flex-direction:column; align-items:center; text-align:center;}}
.st-key-unggah [data-testid="stFileUploaderDropzoneInstructions"] > span {{color:var(--emas);}}
.st-key-unggah [data-testid="stFileUploaderDropzone"] button {{min-height:48px; border-radius:24px; padding:0 24px; background:var(--sogan); color:var(--kremt);
  border:none; box-shadow:inset 0 0 0 1px rgba(201,151,63,.45); font-weight:600;}}
.st-key-unggah [data-testid="stFileUploaderFile"] {{background:var(--permukaan); border:1px solid var(--garis); border-radius:16px; padding:10px 12px;}}
.st-key-pratinjau img {{border-radius:24px; opacity:.6;}}
.st-key-alih {{margin-top:20px !important;}}
.st-key-alih [data-testid="stPageLink"] a {{padding:0 !important; margin:0 !important; background:none !important;}}
.st-key-alih [data-testid="stPageLink"] a p {{font-size:13px !important; font-weight:600; color:var(--emast) !important; text-decoration:underline;}}
/* ---------- hasil ---------- */
[class*="st-key-kelir-"] {{position:relative; border-radius:28px; padding:44px !important; background:var(--kawung-terang),
  radial-gradient(55% 60% at 50% 42%, #FFF7E6 0%, #F4E3C2 55%, #E7CFA3 100%); min-height:420px; justify-content:center;}}
[class*="st-key-kelir-"]::before, [class*="st-key-kelir-"]::after {{content:""; position:absolute; pointer-events:none; border:1px solid var(--emas);}}
[class*="st-key-kelir-"]::before {{inset:10px; border-radius:22px; opacity:.7;}}
[class*="st-key-kelir-"]::after {{inset:14px; border-radius:19px; opacity:.35;}}
[class*="st-key-kelir-"] [data-testid="stElementToolbar"], div[role="dialog"] [data-testid="stElementToolbar"] {{display:none !important;}}
[class*="st-key-kelir-"] img {{border-radius:14px; max-height:560px; object-fit:contain;}}
.r-skala {{position:absolute; right:22px; bottom:22px; display:flex; align-items:center; gap:8px; height:30px; padding:0 12px; border-radius:15px;
  background:rgba(43,27,17,.85); color:var(--kremt); font-size:11px; font-weight:600; z-index:3;}}
.r-skala i {{width:70px; height:6px; border-radius:3px; background:linear-gradient(90deg,#00008F,#0080FF,#80FF80,#FF8000,#800000);}}
[class*="st-key-alat-"] {{flex-wrap:wrap; justify-content:space-between; gap:12px;}}
[class*="st-key-alat-"] [data-testid="stButtonGroup"] {{background:var(--permukaan); border:1px solid var(--garis); border-radius:22px; padding:3px; width:fit-content;}}
[class*="st-key-alat-"] [data-testid="stButtonGroup"] button {{border:none !important; border-radius:19px !important; min-height:38px; padding:0 16px; background:transparent;}}
[class*="st-key-alat-"] [data-testid="stButtonGroup"] button p {{font-size:13px; color:var(--redup);}}
[class*="st-key-alat-"] [data-testid="stButtonGroup"] button[aria-checked="true"] {{background:var(--sogan) !important;}}
[class*="st-key-alat-"] [data-testid="stButtonGroup"] button[aria-checked="true"] p {{color:var(--kremt); font-weight:600;}}
.r-info {{display:flex; flex-direction:column; gap:24px;}}
.r-info h1 {{font-size:60px !important; line-height:1 !important; margin:0 !important; padding:0 !important;}}
.r-info .jul {{font-size:14px; font-weight:600; color:var(--emast);}}
.r-yakin {{display:flex; flex-direction:column; gap:8px;}}
.r-yakin .ats {{display:flex; justify-content:space-between; font-size:13px;}}
.r-yakin .bar {{position:relative; height:5px; border-radius:3px; background:var(--garis);}}
.r-yakin .bar .isi {{position:absolute; left:0; top:0; bottom:0; border-radius:3px; background:linear-gradient(90deg, var(--sogan2), var(--emas));}}
.r-yakin .bar .amb {{position:absolute; top:-4px; width:2px; height:13px; background:var(--sogan);}}
.r-kisah {{font-size:15px; line-height:1.75; color:#3A2B20; text-align:justify; hyphens:none;}}
.r-dialog {{padding:22px 22px 18px; border-radius:18px; background:var(--sogan) var(--kawung-gelap); color:var(--kremt); display:flex; flex-direction:column; gap:10px;}}
.r-dialog blockquote {{margin:0; padding:0; border:none; font-family:var(--serif); font-style:italic; font-weight:500; font-size:22px; line-height:1.35; color:var(--kremt);}}
[class*="st-key-tombol-"] {{gap:10px !important; flex-wrap:nowrap !important;}}
.r-tolak {{position:relative; height:520px; border-radius:28px; overflow:hidden; background:var(--sogan) var(--kawung-gelap); display:flex; align-items:center; justify-content:center;}}
.r-tolak::before {{content:""; position:absolute; inset:14px; border:1px solid var(--emas); border-radius:20px; opacity:.7;}}
/* dialog simpan dan notifikasi bawaan Streamlit */
div[role="dialog"] {{background:var(--krem) !important; border-radius:28px !important;}}
div[role="dialog"] h2 {{font-size:32px !important;}}
div[role="dialog"] [data-testid="stImage"] img {{border-radius:12px; box-shadow:0 20px 50px rgba(0,0,0,.25);}}
.st-key-tombol-dialog {{gap:10px !important;}}
.r-pratinjau {{display:flex; justify-content:center;}}
.r-pratinjau img {{width:340px; max-width:100%; height:auto; border-radius:12px; box-shadow:0 20px 50px rgba(0,0,0,.25);}}
[data-testid="stToast"] {{background:var(--sogan) !important; color:var(--kremt) !important; border-radius:16px !important; border:1px solid rgba(201,151,63,.45);}}
[data-testid="stToast"] p {{color:var(--kremt) !important;}}
[data-testid="stToast"] [data-testid="stIconMaterial"] {{color:#6FCF8E !important;}}
/* ---------- ponsel ---------- */
@media (max-width: 352px) {{ .st-key-hero-tombol {{flex-direction:column !important;}} .st-key-hero-tombol > div {{width:100% !important;}} }}
@media (max-width: 640px) {{
  [data-testid="stMainBlockContainer"] {{padding:0 16px 96px !important;}}
  .st-key-kepala {{height:62px !important; padding:0 16px !important;}}
  .st-key-menu {{display:none !important;}}
  .st-key-bilahbawah {{display:grid !important; grid-template-columns:repeat(3,1fr) !important; position:fixed !important; left:0 !important; right:0 !important; bottom:0 !important; z-index:60 !important; height:calc(64px + env(safe-area-inset-bottom)) !important; padding:6px 16px calc(2px + env(safe-area-inset-bottom)) !important; align-items:end !important; box-sizing:border-box !important; background:var(--permukaan) !important; border-top:1px solid var(--garis) !important; gap:0 !important;}}
  .st-key-bilahbawah [data-testid="stPageLink"] a {{flex-direction:column; gap:3px; height:56px; justify-content:center; align-items:center; padding:0 !important; margin:0 !important; background:none !important;}}
  .st-key-bilahbawah a[data-testid="stPageLink-NavLink"] > span:first-child {{width:52px !important; height:30px; border-radius:15px; display:flex; align-items:center; justify-content:center; margin:0 !important;}}
  .st-key-bilahbawah [data-testid="stIconMaterial"] {{color:var(--redup) !important; font-size:20px;}}
  .st-key-bilahbawah [data-testid="stPageLink"] a p {{font-size:12px !important; color:var(--redup) !important;}}
  .st-key-bilahbawah [class*="-aktif"] a[data-testid="stPageLink-NavLink"] > span:first-child {{background:var(--emas);}}
  .st-key-bilahbawah [class*="-aktif"] [data-testid="stIconMaterial"] {{color:var(--sogan) !important;}}
  .st-key-bilahbawah [class*="-aktif"] [data-testid="stPageLink"] a p {{color:var(--tinta) !important; font-weight:700;}}
  .st-key-gelap-hero {{padding:28px 20px 24px !important;}}
  .r-hero-teks {{gap:16px;}} .r-hero-teks h1 {{font-size:50px !important;}} .r-hero-teks p {{font-size:14px;}}
  .r-hero-gambar {{height:280px; order:2;}} .r-hero-gambar::before {{width:260px; height:260px; top:6px;}} .r-hero-gambar img {{width:300px;}}
  .st-key-hero-tombol {{padding-bottom:0;}}
  .st-key-hero-tombol > div {{flex:1 1 0 !important;}}
  .r-bagian {{padding:48px 0; gap:20px;}} .r-terang {{padding-left:20px; padding-right:20px;}}
  .r-dua, .r-pilar, .r-pahami {{grid-template-columns:1fr; gap:16px;}}
  .r-bab {{gap:10px;}} .r-bab-no {{font-size:17px;}} .r-bab h2 {{font-size:min(36px, calc((100vw - 40px) / 11.8)) !important; line-height:1.08 !important; text-wrap:balance;}} .r-lead {{font-size:14px; line-height:1.6;}}
  .r-pilar > div {{flex-direction:row; padding:18px; gap:14px;}} .r-pilar .ic {{width:44px; height:44px; flex:none;}} .r-pilar b {{font-size:22px;}} .r-pilar span {{font-size:13.5px;}}
  .r-pilar > div > div {{display:flex; flex-direction:column; gap:4px;}}
  .r-pintu {{padding:18px;}} .r-pintu .ic {{width:48px; height:48px;}}
  .r-langkah {{grid-template-columns:1fr; gap:0;}}
  .r-langkah > div {{flex-direction:row; padding:16px 0; background:none; border:none; border-top:1px solid var(--garis); border-radius:0; gap:14px;}}
  .r-langkah .atas {{flex:none;}} .r-langkah .no {{display:none;}} .r-langkah .ic {{width:44px; height:44px;}}
  .r-langkah > div > div:last-child {{display:flex; flex-direction:column; gap:4px;}}
  .r-langkah small {{display:block; font-size:12px; font-weight:700; color:var(--emast);}}
  .r-hindari {{flex-direction:column; align-items:flex-start; gap:12px; padding:20px;}}
  .r-koleksi {{display:flex; overflow-x:auto; gap:14px; margin:0 -16px; padding:0 16px 6px;}}
  .r-koleksi .r-tokoh {{width:200px; flex:none;}} .r-tokoh .pic {{height:210px;}}
  .r-pahami .gb img {{width:250px;}} .r-pahami .baris {{grid-template-columns:1fr; gap:6px; padding:16px 0;}} .r-pahami .baris b {{font-size:22px;}}
  .st-key-tanya {{grid-template-columns:1fr !important; gap:20px !important; padding:48px 20px !important;}}
  .st-key-pintu {{flex-direction:column !important;}}
  [class*="st-key-cta-"] [data-testid="stPageLink"] a {{padding:0 16px !important;}}
  [class*="st-key-cta-"] [data-testid="stPageLink"] a p {{font-size:14px !important; white-space:nowrap;}}
  .st-key-tanya-isi [data-testid="stExpander"] summary p {{font-size:15px;}}
  .st-key-gelap-kaki {{padding:40px 20px calc(8px + 72px + env(safe-area-inset-bottom)) !important; margin-bottom:-96px !important;}}
  .r-kaki .hak {{margin-top:22px; padding-top:14px;}}
  .r-jeda {{height:16px;}}
  [data-testid="stMarkdownContainer"] .r-bab h2 {{font-size:min(7.4vw, 34px) !important; line-height:1.05 !important;}}
  .st-key-bilahbawah {{height:calc(64px + env(safe-area-inset-bottom)) !important; padding:0 8px env(safe-area-inset-bottom) !important; align-items:center !important;}}
  .st-key-bilahbawah > div, .st-key-bilahbawah [class*="st-key-tab-"], .st-key-bilahbawah [data-testid="stElementContainer"], .st-key-bilahbawah [data-testid="stPageLink"] {{width:100% !important; display:flex !important; justify-content:center !important; align-items:center !important; height:64px;}}
  .st-key-bilahbawah [data-testid="stPageLink"] a {{width:100% !important; height:56px !important; justify-content:center !important;}}
  .r-kisah {{text-align:left;}}
  .st-key-hero-tombol [data-testid="stPageLink"] a {{padding:0 12px !important; gap:6px !important;}}
  .st-key-hero-tombol [data-testid="stPageLink"] a p {{font-size:13.5px !important;}}
  .r-br {{display:none;}} .st-key-tanya h2 {{text-wrap:wrap;}}
  .r-judul {{margin-top:16px;}} .r-judul h1 {{font-size:34px !important;}} .r-judul p {{font-size:14px;}}
  .r-jejak {{margin-top:16px;}}
  .st-key-unggah section[data-testid="stFileUploaderDropzone"] {{min-height:300px;}}
  [class*="st-key-kelir-"] {{padding:28px !important; min-height:300px;}}
  .r-info {{gap:22px;}} .r-info h1 {{font-size:40px !important;}}
  .r-tolak {{height:220px;}}
  .stButton button, .stDownloadButton button {{padding:0 18px;}}
}}
</style>"""
    html_(css)


# ------------------------------------------------------------------ kepala, bilah bawah, kaki
def kepala(aktif):
    with st.container(key='kepala', horizontal=True, vertical_alignment='center'):
        html_(logo())
        with st.container(key='menu', horizontal=True, vertical_alignment='center', width='content'):
            for kunci, judul in [('beranda', 'Beranda'), ('pindai', 'Pindai langsung'), ('unggah', 'Unggah foto')]:
                with st.container(key=f"menu-{kunci}{'-aktif' if kunci == aktif else ''}", width='content'):
                    st.page_link(HALAMAN[kunci], label=judul)
            html_("<a class='r-menu' href='./#tatacara' target='_self'>Tata cara</a>")


def bilah_bawah(aktif):
    with st.container(key='bilahbawah', horizontal=True):
        for kunci, judul, ik in [('beranda', 'Beranda', ':material/home:'), ('pindai', 'Pindai', ':material/photo_camera:'),
                                 ('unggah', 'Unggah', ':material/image:')]:
            with st.container(key=f"tab-{kunci}{'-aktif' if kunci == aktif else ''}"):
                st.page_link(HALAMAN[kunci], label=judul, icon=ik)


def tombol_cta(kunci, halaman, judul, ikon_, emas=True):
    with st.container(key=f"cta-{'emas' if emas else 'garis'}-{kunci}", width='content'):
        st.page_link(HALAMAN[halaman], label=judul, icon=ikon_)


def kaki():
    with st.container(key='gelap-kaki'):
        html_("<div class='r-kaki-ajak'>Siap membuka lakon berikutnya?</div>")
        with st.container(key='kaki-tombol', horizontal=True):
            tombol_cta('kaki1', 'pindai', 'Pindai langsung', ':material/photo_camera:')
            tombol_cta('kaki2', 'unggah', 'Unggah foto', ':material/image:', emas=False)
        html_(f"<div class='r-kaki'>{logo(36, gelap=True)}<p>{KEPANJANGAN}. Mengenalkan tokoh Wayang Kulit Purwa Gagrak Surakarta melalui "
              f"kecerdasan buatan.</p><div class='hak'>© 2026 Rupawara · Skripsi Program Studi Teknik Informatika, Universitas Pancasila</div></div>")


def bab(no, nama, aksara, judul):
    return (f"<div class='r-bab'><div class='r-bab-no'><span>{no}</span><span class='garis'></span><i>{nama}</i>"
            f"<span class='jv' lang='jv'>{aksara}</span></div><h2>{judul}</h2></div>")


def judul_halaman(asal, label_, judul, sub):
    html_(f"<div class='r-jejak'><span>{asal}</span><span>/</span><b>{label_}</b></div>"
          f"<div class='r-judul'>{label(label_)}<h1>{judul}</h1><p>{sub}</p></div>")


# ------------------------------------------------------------------ hasil
def info_tokoh(pred):
    t = pred['tokoh']
    return (f"<div class='r-info'><div style='display:flex;flex-direction:column;gap:6px'>{label('Tokoh dikenali')}<h1>{html.escape(t)}</h1>"
            f"<span class='jul'>{html.escape(julukan(t))}</span></div>"
            f"<div class='r-yakin'><div class='ats'><span style='color:{REDUP}'>Keyakinan</span><b>{persen(pred['keyakinan'])}</b></div>"
            f"<div class='bar'><div class='isi' style='width:{100 * min(pred['keyakinan'], 1):.0f}%'></div><div class='amb' style='left:{100 * AMBANG:.0f}%'></div></div>"
            f"<span class='r-kecil' style='font-size:12px'>Nama hanya ditampilkan bila keyakinan di atas {persen(AMBANG)}</span></div>"
            f"<div style='display:flex;flex-direction:column;gap:10px'>{label('Kisah', redup=True)}<p class='r-kisah'>{teks(INFO.loc[t, 'deskripsi'])}</p></div>"
            f"<div class='r-dialog'>{label('Petikan dialog', gelap=True)}<blockquote>“{polos(INFO.loc[t, 'dialog'])}”</blockquote></div></div>")


@st.dialog('Pratinjau kartu', width='medium')
def dialog_simpan(png, nama_berkas, kunci):
    uri = 'data:image/png;base64,' + base64.b64encode(png).decode()
    html_(f"<div class='r-pratinjau'><img src='{uri}' alt='Pratinjau kartu hasil'></div>")
    html_(f"<div class='r-kecil' style='text-align:center;font-size:12px;margin:4px 0 8px'>PNG 1080 × 1350 · siap dibagikan atau dicetak</div>")
    with st.container(horizontal=True, key='tombol-dialog'):
        if st.button('Batal', key='dialog-batal'):
            st.rerun()
        if st.download_button('Unduh kartu', png, file_name=nama_berkas, mime='image/png', type='primary', icon=':material/download:',
                              width='stretch', key='dialog-unduh'):
            st.session_state[f'tersimpan_{kunci}'] = True
            st.session_state['toast_simpan'] = nama_berkas
            st.rerun()


def tampil_hasil(pred, kunci, asal, label_aksi, aksi):
    """Hasil yang dikenali: kiri bidang kelir berisi foto (kotak ornamen atau fokus model), kanan nama, keyakinan, kisah, dialog, tombol."""
    tokoh = pred['tokoh']
    html_(f"<div class='r-jejak'><span>{asal}</span><span>/</span><b>Hasil</b></div><div style='height:24px'></div>")
    kiri, kanan = st.columns([1.2, 1], gap='large')
    with kiri:
        with st.container(key=f'kelir-{kunci}'):
            tempat = st.empty()
            tempat_skala = st.empty()
        with st.container(key=f'alat-{kunci}', horizontal=True, vertical_alignment='center'):
            mode = st.segmented_control('Tampilan', ['Kotak ornamen', 'Fokus model'], default='Kotak ornamen', key=f'mode_{kunci}',
                                        label_visibility='collapsed') or 'Kotak ornamen'
            semua = st.toggle('Semua ornamen', key=f'semua_{kunci}') if mode == 'Kotak ornamen' else False
        jumlah = len(pred['kotak']) if semua else min(MAKS_KOTAK, len(pred['kotak']))
        gambar_kotak = inti.gambar_kotak(pred['foto'], pred['kotak'], jumlah)
        if mode == 'Fokus model':
            if f'cam_{kunci}' not in st.session_state:
                with st.spinner('Menghitung fokus model…'):
                    st.session_state[f'cam_{kunci}'] = CAM(pred['foto'])
            tempat.image(inti.ke_rgb(inti.tumpuk_heatmap(pred['foto'], st.session_state[f'cam_{kunci}'])), width='stretch')
            tempat_skala.markdown("<div class='r-skala'>Rendah<i></i>Tinggi</div>", unsafe_allow_html=True)
            ket = 'Merah menandai bagian yang paling diperhatikan model (Eigen-CAM).'
        else:
            tempat.image(inti.ke_rgb(gambar_kotak), width='stretch')
            ket = (f"Kotak emas: semua {pred['jumlah_ornamen']} ornamen yang terdeteksi." if semua else
                   f"Kotak emas: {jumlah} ornamen terkuat dari {pred['jumlah_ornamen']} yang terdeteksi.")
        html_(f"<div class='r-kecil' style='font-size:12px'>{ket}</div>")
    with kanan:
        html_(info_tokoh(pred))
        html_("<div style='height:24px'></div>")
        nama_berkas = f"Rupawara_{tokoh.replace(' ', '_')}.png"
        tersimpan = st.session_state.get(f'tersimpan_{kunci}', False)
        with st.container(key=f'tombol-{kunci}', horizontal=True):
            if st.button('Tersimpan' if tersimpan else 'Simpan kartu', icon=':material/check:' if tersimpan else ':material/download:',
                         key=f'simpan_{kunci}', width='content'):
                png = inti.kartu_unduhan(gambar_kotak, tokoh, julukan(tokoh), pred['keyakinan'], AMBANG,
                                         INFO.loc[tokoh, 'deskripsi'], INFO.loc[tokoh, 'dialog'])
                dialog_simpan(png, nama_berkas, kunci)
            if st.button(label_aksi, type='primary', width='stretch', key=f'aksi_{kunci}'):
                aksi()
    if st.session_state.pop('toast_simpan', None):
        st.toast(f"**Kartu tersimpan**  \n{nama_berkas} · folder Unduhan", icon=':material/check_circle:')


def tampil_tolak(pred, kunci, asal, aksi):
    html_(f"<div class='r-jejak'><span>{asal}</span><span>/</span><b>Hasil</b></div><div style='height:24px'></div>")
    kiri, kanan = st.columns([1.2, 1], gap='large', vertical_alignment='center')
    kiri.markdown(f"<div class='r-tolak'>{gunungan(120, 'rgba(201,151,63,.35)', SOGAN, 'position:relative')}</div>", unsafe_allow_html=True)
    with kanan:
        html_(f"<div class='r-panel'>{label('Keyakinan ' + persen(pred['keyakinan']), redup=True)}<h1 style='font-size:56px;line-height:1;margin:0;padding:0'>"
              f"Sosok belum dikenali</h1><p class='r-lead'>Agar tidak keliru, nama tokoh hanya ditampilkan saat sistem benar-benar yakin. "
              f"Coba lagi dengan langkah berikut.</p>{daftar(TIPS_KAMERA)}<span class='r-kecil' style='font-size:12px'>Rupawara mengenali "
              f"{', '.join(CFG['kelas'][:-1])}, dan {CFG['kelas'][-1]}.</span></div><div style='height:12px'></div>")
        with st.container(key=f'tombol-tolak-{kunci}', horizontal=True):
            if st.button('Coba lagi', type='primary', key=f'coba_{kunci}', width='content'):
                aksi()
            st.page_link(HALAMAN['beranda'], label='Lihat tata cara', icon=':material/menu_book:')
