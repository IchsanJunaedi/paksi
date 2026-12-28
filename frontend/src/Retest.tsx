import { useState, type FormEvent } from 'react'
import { api, type HasilRetest, type Retest, type Temuan } from './api'
import { DaftarEvidence } from './Evidence'
import { PilihFile } from './komponen'
import { pesanGalat } from './umum'

const HASIL: [HasilRetest, string, string][] = [
  ['diperbaiki', 'Diperbaiki', 'Kelemahan tidak bisa diulang lagi'],
  ['sebagian', 'Sebagian', 'Berkurang, tetapi masih bisa diulang dengan cara lain'],
  ['belum', 'Belum diperbaiki', 'Kelemahan masih sama'],
]
const NAMA = Object.fromEntries(HASIL.map(([k, nama]) => [k, nama])) as Record<HasilRetest, string>
const MAKS = 5

/** Open sampai retest terakhir menyatakan sudah diperbaiki. */
export function StatusRetest({ retest }: { retest: Retest[] }) {
  if (!retest.length) return null
  const beres = retest[0].hasil === 'diperbaiki'
  return <span className={`label ${beres ? 'diterima' : 'perlu_perbaikan'}`}>{beres ? 'Closed' : 'Open'}</span>
}

export function RiwayatRetest({ retest }: { retest: Retest[] }) {
  return (
    <ol className="riwayat-retest">
      {retest.map((r) => (
        <li key={r.id}>
          <p><strong>{NAMA[r.hasil]}</strong> <span className="keterangan">{r.penguji}, {new Date(r.dibuat_pada).toLocaleString('id-ID')}</span></p>
          <p className="catatan">{r.catatan}</p>
          <DaftarEvidence daftar={r.evidence} />
        </li>
      ))}
    </ol>
  )
}

export function FormRetest({ temuanId, accept, onSimpan, onBatal }: {
  temuanId: number; accept: string; onSimpan: (t: Temuan) => void; onBatal: () => void
}) {
  const [hasil, setHasil] = useState<HasilRetest>()
  const [catatan, setCatatan] = useState('')
  const [bukti, setBukti] = useState<File[]>([])
  const [galat, setGalat] = useState('')
  const [sibuk, setSibuk] = useState(false)

  async function kirim(e: FormEvent) {
    e.preventDefault()
    if (!bukti.length) return setGalat('Lampirkan minimal satu bukti retest.')
    const data = new FormData()
    data.append('hasil', hasil!)
    data.append('catatan', catatan)
    bukti.forEach((f) => data.append('file', f))
    setGalat('')
    setSibuk(true)
    try {
      onSimpan(await api<Temuan>(`/temuan/${temuanId}/retest`, 'POST', data))
    } catch (err) {
      setGalat(pesanGalat(err))
      setSibuk(false)
    }
  }

  return (
    <form className="langkah" onSubmit={kirim}>
      <h4>Catat hasil retest</h4>
      <fieldset className="pilih-hasil">
        <legend>Hasil</legend>
        {HASIL.map(([k, nama, ket]) => (
          <label className="radio" key={k}><input type="radio" name={`hasil-${temuanId}`} required checked={hasil === k} onChange={() => setHasil(k)} /> <span>{nama}<span className="keterangan">{ket}</span></span></label>
        ))}
      </fieldset>
      <label>Catatan<textarea rows={3} required minLength={5} maxLength={5000} placeholder="Apa yang diuji ulang dan apa hasilnya" value={catatan} onChange={(e) => setCatatan(e.target.value)} /></label>
      {bukti.map((f, n) => (
        <div className="baris-bukti dua-kolom-bukti" key={n}><span>{f.name}</span><button type="button" className="sekunder" aria-label={`Hapus ${f.name}`} onClick={() => setBukti(bukti.filter((_, m) => m !== n))}>Hapus</button></div>
      ))}
      <PilihFile label="Tambah bukti retest" accept={accept} disabled={sibuk || bukti.length >= MAKS} onPilih={(f) => { setBukti([...bukti, f]); setGalat('') }} />
      <p className="keterangan">Hasil retest tidak bisa diubah setelah disimpan. Kalau diuji lagi, catat retest baru.</p>
      {galat && <p className="galat" role="alert">{galat}</p>}
      <div className="aksi">
        <button type="button" className="sekunder" onClick={onBatal}>Batal</button>
        <button disabled={sibuk}>{sibuk ? 'Menyimpan…' : 'Simpan hasil retest'}</button>
      </div>
    </form>
  )
}
