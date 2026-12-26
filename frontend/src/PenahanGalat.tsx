import { Component, type ReactNode } from 'react'

/** Error di tampilan menampilkan pesan, bukan halaman kosong. */
export class PenahanGalat extends Component<{ children: ReactNode }, { galat: boolean }> {
  state = { galat: false }

  static getDerivedStateFromError() {
    return { galat: true }
  }

  render() {
    if (!this.state.galat) return this.props.children
    return (
      <main className="kartu halaman-galat" role="alert">
        <h1>Halaman ini gagal ditampilkan</h1>
        <p>Muat ulang halaman. Kalau aplikasi baru diperbarui, hentikan dan jalankan lagi ./run.sh.</p>
        <div className="aksi">
          <button className="sekunder" onClick={() => { location.hash = ''; location.reload() }}>Ke halaman utama</button>
          <button onClick={() => location.reload()}>Muat ulang</button>
        </div>
      </main>
    )
  }
}
