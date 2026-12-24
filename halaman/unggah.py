"""Unggah foto: foto wayang dari galeri atau komputer langsung dikenali setelah dipilih."""
import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageOps

import inti
import ui
from ui import html_, label

nomor = st.session_state.get('nomor_unggah', 0)


def foto_lain():
    st.session_state.pop('hasil_unggah', None)
    st.session_state['nomor_unggah'] = nomor + 1
    st.rerun()


hasil = st.session_state.get('hasil_unggah')
if hasil is not None:
    kunci = f'unggah_{nomor}'
    if hasil['keyakinan'] >= ui.AMBANG:
        ui.tampil_hasil(hasil, kunci, 'Unggah foto', 'Pilih foto lain', foto_lain)
    else:
        ui.tampil_tolak(hasil, kunci, 'Unggah foto', foto_lain)


def halaman_unggah():
    ui.judul_halaman('Beranda', 'Unggah foto', 'Kenali dari foto wayang', 'Hasil langsung muncul setelah foto dipilih, tanpa tombol tambahan.')
    kiri, kanan = st.columns([1.6, 1], gap='large')
    with kiri:
        with st.container(key='unggah'):
            berkas = st.file_uploader('Pilih foto wayang', type=['jpg', 'jpeg', 'png', 'webp'], key=f'berkas_{nomor}', label_visibility='collapsed')
        tempat = st.container(key='pratinjau')
    with kanan:
        html_(f"<div class='r-panel'>{label('Foto yang baik')}<h2>Agar mudah dikenali</h2>{ui.daftar(ui.TIPS_FOTO)}"
              "<p class='r-kecil'>Foto hanya diproses untuk dikenali dan tidak disimpan.</p></div>")
        with st.container(key='alih', horizontal=True, vertical_alignment='center', gap='small'):
            html_("<span class='r-kecil'>Ada wayang di depanmu?</span>")
            st.page_link(ui.HALAMAN['pindai'], label='Pindai langsung')

    if berkas is not None:
        try:
            pil = ImageOps.exif_transpose(Image.open(berkas)).convert('RGB')
        except Exception:
            st.error('Berkas tidak dapat dibaca sebagai gambar. Coba foto lain.')
            return
        with tempat:
            st.image(pil, width='stretch')
            with st.spinner('Mengenali tokoh…'), ui.kunci_model():
                pred = inti.prediksi(ui.MODEL, cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR), ui.CFG)
        st.session_state['hasil_unggah'] = pred
        st.rerun()


if hasil is None:
    halaman_unggah()
