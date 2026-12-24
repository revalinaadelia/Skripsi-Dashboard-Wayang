"""Beranda: perkenalan Rupawara, tata cara memindai, lima tokoh, pengenalan wayang purwa, dan tanya jawab."""
import html

import streamlit as st
import streamlit.components.v1 as components

import ui
from ui import html_, ikon, label

# 01 · banner perkenalan
with st.container(key='gelap-hero'):
    kiri, kanan = st.columns([1.05, 1], gap='large')
    with kiri:
        html_(f"<div class='r-hero-teks'>{label('Rupawara · Wayang Kulit Purwa Gagrak Surakarta', gelap=True)}"
              "<h1>Setiap tokoh menyimpan lakon.</h1>"
              "<p>Rupawara adalah pemandu digital untuk mengenali tokoh wayang kulit dengan kecerdasan buatan. Arahkan kamera atau unggah "
              "foto, lalu temukan nama tokoh, kisah, dan ornamen yang menjadi cirinya.</p></div>")
        with st.container(key='hero-tombol', horizontal=True):
            ui.tombol_cta('hero1', 'pindai', 'Pindai langsung', ':material/photo_camera:')
            ui.tombol_cta('hero2', 'unggah', 'Unggah foto', ':material/image:', emas=False)
    with kanan:
        html_(f"<div class='r-hero-gambar'><img src='{ui.data_gambar('titik_gatotkaca_emas.png')}' alt='Ilustrasi titik Gatot Kaca'></div>")
html_("<div class='r-parang'></div>")

# 01 Kenali · apa itu Rupawara
PILAR = [(ui.I_PINDAI, 'Kenali tokoh', 'Model YOLOv11 mengenali lima tokoh wayang dari wujud dan ornamennya.'),
         (ui.I_MATA, 'Sorot ornamen', 'Eigen-CAM menunjukkan bagian yang paling diperhatikan model, agar hasilnya bisa diperiksa.'),
         (ui.I_BUKU, 'Simak kisahnya', 'Setiap tokoh hadir dengan kisah singkat, petikan dialog, dan kartu yang bisa disimpan.')]
html_(f"<div class='r-bagian' style='padding-bottom:20px'><div class='r-dua'>{ui.bab('01', 'Kenali', 'ꦏꦼꦤꦭꦶ', 'Apa itu Rupawara?')}"
      f"<p class='r-lead'>Rupawara, {ui.KEPANJANGAN}, dikembangkan dalam penelitian skripsi untuk membantu pengunjung museum mengenali lima "
      "tokoh Wayang Kulit Purwa Gagrak Surakarta, sekaligus memperlihatkan ornamen yang menjadi dasar pengenalannya.</p></div>"
      "<div class='r-pilar'>" + ''.join(f"<div><span class='ic'>{ikon(p, 22)}</span><div><b>{t}</b><span>{d}</span></div></div>" for p, t, d in PILAR)
      + f"</div><span style='font-size:14px;font-weight:600;color:{ui.REDUP}'>Mulai dari mana?</span></div>")
with st.container(key='pintu', horizontal=True):
    for kunci, hal, gelap, ik, judul, ket in [('pindai', 'pindai', True, ui.I_KAMERA, 'Pindai langsung', 'Arahkan kamera ke wayang, hasil terkunci otomatis.'),
                                              ('unggah', 'unggah', False, ui.I_GAMBAR, 'Unggah foto', 'Pilih foto wayang dari galeri atau komputer.')]:
        with st.container(key=f'pintu-{kunci}'):
            html_(f"<div class='r-pintu{' gelap' if gelap else ''}'><span class='ic'>{ikon(ik, 22)}</span><span class='t'><b>{judul}</b>"
                  f"<span>{ket}</span></span><span class='pnh'>{ikon(ui.I_PANAH, 20)}</span></div>")
            st.page_link(ui.HALAMAN[hal], label=judul)
html_("<div class='r-jeda'></div>")

# 02 Pindai · tata cara memindai
LANGKAH = [(ui.I_WAYANG, 'Siapkan wayang', 'Pegang wayang tegak pada gagangnya. Latar polos membantu, tetapi tidak wajib.'),
           (ui.I_KAMERA, 'Buka Pindai langsung', 'Pilih menu Pindai langsung, lalu tekan MULAI KAMERA dan izinkan browser memakai kamera.'),
           (ui.I_BINGKAI, 'Penuhi bingkai', 'Arahkan kamera hingga seluruh wayang masuk dan memenuhi bingkai emas di layar.'),
           (ui.I_PONSEL, 'Tahan sejenak', 'Tahan stabil sekitar dua detik. Hasil terkunci otomatis tanpa memotret.'),
           (ui.I_MATA, 'Baca dan simpan', 'Simak kisah dan dialognya, lihat Fokus model, lalu simpan kartunya.')]
HINDARI = [(ui.I_CAHAYA, 'Hindari cahaya silau atau terlalu gelap'), (ui.I_LAYAR, 'Jangan memindai dari layar HP atau monitor; pindai wayang aslinya'),
           (ui.I_PINDAI, 'Hindari beberapa wayang sekaligus dalam satu gambar')]
html_(f"<div id='tatacara' class='r-bagian r-terang'><div class='r-dua'>{ui.bab('02', 'Pindai', 'ꦥꦶꦤ꧀ꦢꦻ', 'Tata cara memindai wayang')}"
      "<p class='r-lead'>Lima langkah singkat agar tokoh dikenali dengan tepat. Cara yang sama berlaku untuk foto yang diunggah: pastikan wayang "
      "terlihat utuh dan jelas.</p></div><div class='r-langkah'>" + ''.join(
          f"<div><div class='atas'><span class='ic'>{ikon(p, 21)}</span><span class='no'>{i}</span></div><div><small>Langkah {i}</small><b>{t}</b>"
          f"<span class='d'>{d}</span></div></div>" for i, (p, t, d) in enumerate(LANGKAH, 1)) + "</div>"
      f"<div class='r-hindari'><span>{label('Hindari', gelap=True)}</span>" + ''.join(
          f"<span>{ikon(p, 18, ui.EMAS_MUDA)}{t}</span>" for p, t in HINDARI) + "</div></div>")

# 03 Kenali · lima tokoh
html_(f"<div id='tokoh' class='r-bagian'><div class='r-dua'>{ui.bab('03', 'Kenali', 'ꦏꦼꦤꦭꦶ', 'Lima tokoh, lima watak')}"
      "<p class='r-lead' style='justify-self:end;max-width:420px'>Sosok di luar kelima tokoh ini akan dinyatakan belum dikenali, agar sistem tidak "
      "menebak.</p></div><div class='r-koleksi'>" + ''.join(
          f"<div class='r-tokoh'><div class='pic'><span>0{i}</span><img src='{ui.foto_tokoh(t)}' alt='{html.escape(t)}'></div><div class='pr'></div>"
          f"<div class='isi'><b>{html.escape(t)}</b><em>{html.escape(ui.julukan(t))}</em><span>{ui.polos(ui.INFO.loc[t, 'deskripsi'])}</span></div></div>"
          for i, t in enumerate(ui.CFG['kelas'], 1)) + "</div></div>")

# 04 Pahami · wayang kulit purwa
PAHAMI = [('Purwa', 'Wayang purwa membawakan lakon dari Mahabharata dan Ramayana, dua sumber cerita tertua dalam pewayangan Jawa.'),
          ('Gagrak Surakarta', 'Gaya keraton Surakarta, dengan bentuk, proporsi, dan tatahan yang berbeda dari gagrak Yogyakarta.'),
          ('Tatah & sungging', 'Kulit dipahat menjadi pola lubang titik-titik (tatah), lalu diwarnai dengan teliti (sungging).')]
html_(f"<div id='pahami' class='r-bagian r-terang' style='background:{ui.KREM}'><div class='r-pahami'><div class='gb'>"
      f"<img src='{ui.data_gambar('titik_semar_sogan.png')}' alt='Ilustrasi titik Semar'></div><div style='display:flex;flex-direction:column;gap:32px'>"
      f"{ui.bab('04', 'Pahami', 'ꦥꦲꦩꦶ', 'Mengenal wayang kulit purwa')}<p class='r-lead'>Diakui UNESCO sebagai Warisan Budaya Takbenda sejak 2003, "
      "wayang kulit adalah seni yang dibaca lewat wujudnya: setiap lekuk, warna, dan tatahan menandai siapa tokohnya.</p><div>" + ''.join(
          f"<div class='baris'><b>{t}</b><span>{d}</span></div>" for t, d in PAHAMI) + "</div></div></div></div>")

# 05 Tanya · tanya jawab (st.expander bawaan Streamlit)
TANYA = [('Apakah foto saya disimpan?', 'Tidak. Kamera hanya membaca gambar secara langsung untuk dikenali, dan foto dari galeri tidak disimpan.'),
         ('Tokoh apa saja yang bisa dikenali?', 'Arjuna, Bima, Gatot Kaca, Semar, dan Suryaputra.'),
         ('Mengapa muncul “Sosok belum dikenali”?', f'Nama hanya ditampilkan bila keyakinan sistem di atas {ui.persen(ui.AMBANG)}, agar tidak keliru menebak.'),
         ('Bisakah untuk wayang gaya daerah lain?', 'Model dilatih dengan wayang gagrak Surakarta, sehingga gaya lain mungkin belum dikenali dengan tepat.')]
with st.container(key='tanya'):
    html_(ui.bab('05', 'Tanya', 'ꦠꦚ', 'Pertanyaan yang sering <br class="r-br">muncul'))
    with st.container(key='tanya-isi'):
        for i, (q, a) in enumerate(TANYA):
            with st.expander(q, expanded=(i == 0)):
                st.markdown(a)

ui.kaki()

# Menu "Tata cara" membuka #tatacara; Streamlit tidak menggulir otomatis ke jangkar, jadi digulir dengan skrip kecil.
with st.container(key='gulir'):
    components.html("""<script>
const p = window.parent;
function gulir() { if (p.location.hash === '#tatacara') { const el = p.document.getElementById('tatacara'); if (el) el.scrollIntoView({behavior: 'smooth', block: 'start'}); } }
setTimeout(gulir, 700); p.addEventListener('hashchange', gulir);
</script>""", height=0)
