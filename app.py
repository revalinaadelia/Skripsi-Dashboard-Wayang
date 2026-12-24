"""Rupawara (Ruang Pengenalan Wayang dan Ragam Atribut): pengenal tokoh Wayang Kulit Purwa Gagrak Surakarta
dengan YOLOv11 dan Eigen-CAM. Jalankan: streamlit run app.py"""
import streamlit as st

import inti

st.set_page_config(page_title='Rupawara', page_icon=str(inti.ASET / 'gatotkaca.webp'), layout='wide', initial_sidebar_state='collapsed')

import ui  # noqa: E402  (dimuat setelah set_page_config karena memuat model dengan cache)

ui.HALAMAN.update(
    beranda=st.Page('halaman/beranda.py', title='Beranda', icon=':material/home:', default=True),
    pindai=st.Page('halaman/pindai.py', title='Pindai langsung', icon=':material/photo_camera:', url_path='pindai'),
    unggah=st.Page('halaman/unggah.py', title='Unggah foto', icon=':material/image:', url_path='unggah'),
)
navigasi = st.navigation(list(ui.HALAMAN.values()), position='hidden')
aktif = {v.url_path: k for k, v in ui.HALAMAN.items()}.get(navigasi.url_path, 'beranda')
ui.pasang_gaya()
ui.kepala(aktif)
navigasi.run()
ui.bilah_bawah(aktif)
