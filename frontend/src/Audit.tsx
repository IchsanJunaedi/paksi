import { useCallback, useEffect, useState } from 'react'
import { api, type BarisAudit, type HalamanAudit, type Proyek } from './api'
import { GagalMuat, Kosong, Memuat } from './komponen'
import { NAMA_PERAN, pesanGalat } from './umum'

const AKSI: Record<string, string> = {
  login: 'Masuk', login_demo: 'Masuk lewat akun demo', buat_klien: 'Membuat klien', buat_proyek: 'Membuat proyek',
  atur_anggota: 'Mengatur tim', upload_scope: 'Mengunggah scope', ubah_scope: 'Mengubah scope', setujui_scope: 'Menyetujui scope',
  buat_temuan: 'Membuat temuan', ubah_temuan: 'Mengubah temuan', tambah_evidence: 'Menambah evidence', kirim_temuan: 'Mengirim temuan',
  terima_temuan: 'Menerima temuan', kembalikan_temuan: 'Mengembalikan temuan', generate_laporan: 'Membuat draf laporan',
  ubah_laporan: 'Mengubah laporan', ajukan_laporan: 'Mengajukan laporan', setujui_laporan: 'Menyetujui laporan',
  kembalikan_laporan: 'Mengembalikan laporan', unduh_pdf: 'Mengunduh PDF laporan', unduh_docx: 'Mengunduh DOCX laporan',
  'tool:simpan_scope_draf': 'Menyimpan draf scope', 'tool:tandai_info_kurang': 'Menandai info scope yang kurang',
  'tool:baca_scope': 'Membaca scope', 'tool:cek_target_dalam_scope': 'Mengecek target dengan scope',
  'tool:cari_temuan_mirip': 'Mencari temuan mirip', 'tool:baca_temuan': 'Membaca temuan', 'tool:minta_perbaikan': 'Meminta perbaikan temuan',
  'tool:terima_temuan': 'Menerima temuan', 'tool:baca_proyek': 'Membaca proyek', 'tool:daftar_temuan_diterima': 'Membaca daftar temuan diterima',
  'tool:simpan_draf_laporan': 'Menyimpan draf laporan',
}
const OBJEK: Record<string, string> = { temuan: 'temuan', laporan: 'laporan', scope_versi: 'scope', klien: 'klien', proyek: 'proyek' }

const objek = (o: string) => {
  const [jenis, id] = o.split(':')
  return OBJEK[jenis] ? `${OBJEK[jenis]} #${id}` : ''
}

function Baris({ b }: { b: BarisAudit }) {
  const { contoh, ...detail } = b.detail
  const isi = Object.entries(detail).filter(([, v]) => v !== '' && v !== null)
  const ai = b.aktor === 'ai'
  return (
    <li className={`audit ${b.aktor}`}>
      <div className="audit-kepala">
        <span className={`label ${ai ? 'ai' : ''}`}>{ai ? 'AI' : 'Manusia'}</span>
        <strong>{AKSI[b.aksi] ?? b.aksi}</strong>
        {detail.berhasil === false && <span className="label perlu_perbaikan">Ditolak sistem</span>}
        {contoh === true && <span className="label">Data contoh</span>}
      </div>
      <p className="keterangan">
        {[ai ? 'Agen AI' : `${b.nama ?? 'Pengguna'}${b.peran ? ` (${NAMA_PERAN[b.peran]})` : ''}`, objek(b.objek),
          new Date(b.waktu).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })].filter(Boolean).join(' · ')}
        {b.proyek_id && b.proyek && <> · <a href={`#proyek/${b.proyek_id}`}>{b.proyek}</a></>}
      </p>
      {isi.length > 0 && (
        <details>
          <summary>Rincian</summary>
          <pre>{isi.map(([k, v]) => `${k}: ${typeof v === 'string' ? v : JSON.stringify(v)}`).join('\n').slice(0, 4000)}</pre>
        </details>
      )}
    </li>
  )
}

export function HalamanAudit() {
  const [aktor, setAktor] = useState('')
  const [proyekId, setProyekId] = useState('')
  const [proyek, setProyek] = useState<Proyek[]>([])
  const [data, setData] = useState<HalamanAudit>()
  const [galat, setGalat] = useState('')
  const [memuatLagi, setMemuatLagi] = useState(false)

  const ambil = useCallback((sebelum?: number) => {
    const q = new URLSearchParams()
    if (aktor) q.set('aktor', aktor)
    if (proyekId) q.set('proyek_id', proyekId)
    if (sebelum) q.set('sebelum', String(sebelum))
    return api<HalamanAudit>(`/audit?${q}`)
  }, [aktor, proyekId])

  const [ulang, setUlang] = useState(0)
  useEffect(() => {
    let aktif = true // jawaban filter lama tidak boleh menimpa filter baru
    ambil().then((d) => { if (aktif) { setData(d); setGalat('') } }, (e) => { if (aktif) setGalat(pesanGalat(e)) })
    return () => { aktif = false }
  }, [ambil, ulang])
  useEffect(() => { api<Proyek[]>('/proyek').then(setProyek, () => {}) }, [])

  async function lagi() {
    if (!data) return
    setMemuatLagi(true)
    try {
      const d = await ambil(data.baris[data.baris.length - 1].id)
      setData({ ...d, baris: [...data.baris, ...d.baris] })
    } catch (e) {
      setGalat(pesanGalat(e))
    } finally {
      setMemuatLagi(false)
    }
  }
  const ganti = (atur: (v: string) => void) => (e: { target: { value: string } }) => { setData(undefined); atur(e.target.value) }

  return (
    <>
      <h1>Jejak audit</h1>
      <p className="keterangan">Semua aksi manusia dan setiap langkah AI, terbaru di atas.</p>
      <div className="dua saring">
        <label>Pelaku
          <select value={aktor} onChange={ganti(setAktor)}>
            <option value="">Semua</option><option value="manusia">Manusia</option><option value="ai">AI</option>
          </select>
        </label>
        <label>Proyek
          <select value={proyekId} onChange={ganti(setProyekId)}>
            <option value="">Semua proyek</option>
            {proyek.map((p) => <option key={p.id} value={p.id}>{p.nama}</option>)}
          </select>
        </label>
      </div>
      {data && <p className="keterangan">Panggilan AI hari ini: {data.ai_hari_ini.terpakai} dari {data.ai_hari_ini.batas}.</p>}
      {galat && <GagalMuat pesan={galat} onCoba={() => { setGalat(''); setUlang((n) => n + 1) }} />}
      {!data && !galat && <Memuat teks="Memuat jejak audit…" />}
      {data?.baris.length === 0 && <Kosong judul="Belum ada catatan">Tidak ada aksi yang cocok dengan saringan ini.</Kosong>}
      {!!data?.baris.length && <ul className="daftar-audit">{data.baris.map((b) => <Baris key={b.id} b={b} />)}</ul>}
      {data?.ada_lagi && <button className="sekunder" disabled={memuatLagi} onClick={lagi}>{memuatLagi ? 'Memuat…' : 'Tampilkan lebih banyak'}</button>}
    </>
  )
}
