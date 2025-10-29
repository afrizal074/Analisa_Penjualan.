import streamlit as st
import pandas as pd
import altair as alt
import numpy as np

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="Hasil Untung Rugi",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- JUDUL ---
st.title("Hasil Analisa Untung Rugi Penjualan")
st.markdown("Upload file CSV atau Excel → Analisis otomatis + Visual Interaktif")

# --- UPLOAD FILE ---
uploaded_file = st.file_uploader(
    "Pilih file CSV atau Excel",
    type=["csv", "xlsx"],
    help="File harus punya kolom: Tanggal, Harga Beli, Barang, Total barang, Harga Jual Satuan"
)

if uploaded_file is not None:
    # --- BACA FILE ---
    try:
        if uploaded_file.name.endswith('.xlsx'):
            df_raw = pd.read_excel(uploaded_file, header=0)
        else:
            df_raw = pd.read_csv(uploaded_file, header=0)
        
        st.success(f"File berhasil dimuat: **{uploaded_file.name}**")
    except Exception as e:
        st.error(f"Gagal membaca file: {e}")
        st.stop()

    # --- BERSIHKAN DATA ---
    @st.cache_data
    def clean_data(df):
        if df.shape[1] < 5:
            st.error("File harus punya minimal 5 kolom!")
            return None

        # Ambil kolom mulai dari indeks 4 (sesuai format asli)
        if df.shape[1] > 4:
            df = df.iloc[:, 4:].copy()
        else:
            df = df.copy()

        # Hapus baris kosong terakhir (jika ada)
        if not df.empty:
            df = df.iloc[:-1, :]

        # Bersihkan nama kolom
        df.columns = df.columns.str.strip()

        # Pastikan kolom penting ada
        required_cols = ['Harga Beli', 'Total barang', 'Harga Jual Satuan', 'Barang']
        if not all(col in df.columns for col in required_cols):
            st.error(f"Kolom yang diperlukan: {required_cols}")
            return None

        # Konversi ke numerik
        numeric_cols = ['Harga Beli', 'Total barang', 'Harga Jual Satuan']
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # Hapus baris dengan NaN
        df = df.dropna(subset=numeric_cols + ['Barang'])

        # Cek Total barang = 0
        if (df['Total barang'] == 0).any():
            st.error("Ada 'Total barang' = 0 → Tidak bisa hitung harga satuan!")
            return None

        return df.reset_index(drop=True)

    data_bersih = clean_data(df_raw)

    if data_bersih is not None:
        # --- ANALISIS ---
        def perform_analysis(df):
            df = df.copy()
            df['Harga Beli Satuan'] = df['Harga Beli'] / df['Total barang']
            df['Total Pendapatan'] = df['Harga Jual Satuan'] * df['Total barang']
            df['Untung/Rugi'] = df['Total Pendapatan'] - df['Harga Beli']
            df['Persentase Untung (%)'] = (df['Untung/Rugi'] / df['Harga Beli']) * 100
            df['Untung/Rugi per Barang'] = df['Harga Jual Satuan'] - df['Harga Beli Satuan']
            return df

        df_hasil = perform_analysis(data_bersih)

        # --- TAMPILKAN TABEL HASIL ---
        st.header("Hasil Analisis")
        st.dataframe(df_hasil.round(2), use_container_width=True)

        # --- VISUALISASI ALTAIR ---
        st.header("Visualisasi Interaktif")

        # Chart 1: Total Untung/Rugi
        chart1 = alt.Chart(df_hasil).mark_bar().encode(
            x=alt.X('Barang:N', sort='-y', title='Barang'),
            y=alt.Y('Untung/Rugi:Q', title='Untung/Rugi (IDR)'),
            color=alt.condition(
                alt.datum['Untung/Rugi'] < 0,
                alt.value('#e74c3c'),  # Merah
                alt.value('#3498db')   # Biru
            ),
            tooltip=[
                alt.Tooltip('Barang:N'),
                alt.Tooltip('Untung/Rugi:Q', format=',.0f', title='Untung/Rugi'),
                alt.Tooltip('Total Pendapatan:Q', format=',.0f', title='Pendapatan')
            ]
        ).properties(
            title='Total Untung/Rugi per Barang',
            width=700,
            height=400
        ).interactive()

        # Chart 2: Persentase Untung
        chart2 = alt.Chart(df_hasil).mark_bar().encode(
            x=alt.X('Barang:N', sort='-y', title='Barang'),
            y=alt.Y('Persentase Untung (%):Q', title='Keuntungan (%)'),
            color=alt.condition(
                alt.datum['Persentase Untung (%)'] < 0,
                alt.value('#e74c3c'),
                alt.value('#3498db')
            ),
            tooltip=[
                alt.Tooltip('Barang:N'),
                alt.Tooltip('Persentase Untung (%):Q', format='.2f'),
                alt.Tooltip('Untung/Rugi per Barang:Q', format=',.0f')
            ]
        ).properties(
            title='Persentase Keuntungan (%) per Barang',
            width=700,
            height=400
        ).interactive()

        # Chart 3: Harga Beli vs Jual (Satuan)
        df_melt = df_hasil.melt(
            id_vars='Barang',
            value_vars=['Harga Beli Satuan', 'Harga Jual Satuan'],
            var_name='Tipe Harga',
            value_name='Harga (IDR)'
        )

        chart3 = alt.Chart(df_melt).mark_bar().encode(
            x=alt.X('Barang:N', title='Barang'),
            y=alt.Y('Harga (IDR):Q', title='Harga Satuan (IDR)'),
            color=alt.Color('Tipe Harga:N',
                            scale=alt.Scale(domain=['Harga Beli Satuan', 'Harga Jual Satuan'],
                                            range=['#e74c3c', '#3498db'])),
            xOffset='Tipe Harga:N',
            tooltip=[
                alt.Tooltip('Barang:N'),
                alt.Tooltip('Tipe Harga:N'),
                alt.Tooltip('Harga (IDR):Q', format=',.0f')
            ]
        ).properties(
            title='Perbandingan Harga Beli vs Jual Satuan',
            width=100,
            height=400
        ).interactive()

        # Atur rotasi label X
        chart3 = chart3.configure_axisX(labelAngle=-45)

        # --- TAMPILKAN CHART ---
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("1. Total Untung/Rugi")
            st.altair_chart(chart1, use_container_width=True)
        with col2:
            st.subheader("2. Persentase Keuntungan")
            st.altair_chart(chart2, use_container_width=True)

        st.subheader("3. Harga Beli vs Jual (Satuan)")
        st.altair_chart(chart3, use_container_width=True)

        # --- DATA MENTAH (Opsional) ---
        with st.expander("Lihat Data Mentah (Setelah Dibersihkan)"):
            st.dataframe(data_bersih)

        # --- RINGKASAN ---
        st.markdown("---")
        total_untung = df_hasil['Untung/Rugi'].sum()
        st.metric("Total Untung/Rugi Keseluruhan", f"Rp {total_untung:,.0f}")

else:
    st.info("Silakan upload file CSV atau Excel untuk memulai analisis.")
    st.markdown("""
    ### Format File yang Didukung:
    """)