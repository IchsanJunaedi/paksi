import { useEffect, useState, type FormEvent } from 'react'
import { api, type Klien, type Method, type Peran, type Proyek, type RingkasProyek } from './api'
import { AntreanTemuan } from './Antrean'
import { GagalMuat, Kosong, Memuat } from './komponen'
import { NAMA_METHOD, NAMA_STATUS, pesanGalat, tanggal } from './umum'

const KLIEN_BARU = 'baru'

function FormProyek() {
  const [klien, setKlien] = useState<Klien[]>([])
  const [klienId, setKlienId] = useState(KLIEN_BARU)
  const [namaKlien, setNamaKlien] = useState('')
  const [nama, setNama] = useState('')
  const [method, setMethod] = useState<Method>('grey_box')
  const [deadline, setDeadline] = useState('')
  const [galat, setGalat] = useState('')
  const [memuat, setMemuat] = useState(false)

  useEffect(() => {
    api<Klien[]>('/klien').then(setKlien, (e) => setGalat(pesanGalat(e)))
  }, [])

  async function kirim(e: FormEvent) {
    e.preventDefault()
    setGalat('')
    setMemuat(true)
    try {
      let id = Number(klienId)
      if (klienId === KLIEN_BARU) {
        const baru = await api<Klien>('/klien', 'POST', { nama: namaKlien })
        // Kalau pembuatan proyek gagal, percobaan berikutnya memakai klien yang sudah dibuat ini.
        setKlien((k) => [...k, baru])
        setKlienId(String(baru.id))
        id = baru.id
      }
      const proyek = await api<Proyek>('/proyek', 'POST', { klien_id: id, nama, method, deadline })
      location.hash = `proyek/${proyek.id}`
    } catch (err) {
      setGalat(pesanGalat(err))
      setMemuat(false)
    }
  }

  return (
    <details className="kartu">
      <summary>Buat proyek</summary>
      <form onSubmit={kirim}>
        <label>
          Klien
          <select value={klienId} onChange={(e) => setKlienId(e.target.value)}>
            <option value={KLIEN_BARU}>Klien baru</option>
            {klien.map((k) => <option key={k.id} value={k.id}>{k.nama}</option>)}
          </select>
        </label>
        {klienId === KLIEN_BARU && (
          <label>Nama klien<input required maxLength={200} value={namaKlien} onChange={(e) => setNamaKlien(e.target.value)} /></label>
        )}
        <label>Nama proyek<input required maxLength={200} value={nama} onChange={(e) => setNama(e.target.value)} /></label>
        <label>
          Metode
          <select value={method} onChange={(e) => setMethod(e.target.value as Method)}>
            {Object.entries(NAMA_METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>Deadline laporan<input type="date" required value={deadline} onChange={(e) => setDeadline(e.target.value)} /></label>
        {galat && <p className="galat" role="alert">{galat}</p>}
        <button disabled={memuat}>{memuat ? 'Menyimpan…' : 'Buat proyek'}</button>
      </form>
    </details>
  )
}

const sisa = (n: number) => (n < 0 ? `Lewat ${-n} hari` : n === 0 ? 'Hari ini' : `${n} hari lagi`)
const MENDESAK = 7

/** Yang menunggu tindakan dari peran ini. */
function tugas(p: RingkasProyek, peran: Peran): string[] {
  const t: string[] = []
  if (peran === 'pm') {
    if (p.status === 'draft') t.push('Unggah scope')
    if (p.scope_menunggu) t.push('Periksa scope')
    if (p.status_laporan === 'diajukan') t.push('Periksa laporan')
  }
  if (peran === 'redteam' && p.temuan_perlu_perbaikan) t.push(`Perbaiki ${p.temuan_perlu_perbaikan} temuan`)
  if (peran === 'tw') {
    if (p.temuan_dikirim) t.push(`Periksa ${p.temuan_dikirim} temuan`)
    if (p.status_laporan === 'dikembalikan') t.push('Perbaiki laporan')
  }
  return t
}

function KartuProyek({ p, peran }: { p: RingkasProyek; peran: Peran }) {
  const selesai = p.status === 'selesai'
  const gaya = selesai ? '' : p.sisa_hari < 0 ? 'lewat' : p.sisa_hari <= MENDESAK ? 'perlu_perbaikan' : ''
  return (
    <li>
      <a className={`kartu proyek ${peran}`} href={`#proyek/${p.id}`}>
        <div>
          <strong>{p.nama}</strong>
          <span className="keterangan">{p.klien} · {NAMA_METHOD[p.method]}</span>
        </div>
        <div>
          <span className="keterangan">Status</span>
          <span>{NAMA_STATUS[p.status]}</span>
        </div>
        <div>
          <span className="keterangan">Deadline</span>
          <span>{tanggal(p.deadline)} {!selesai && <span className={`label ${gaya}`}>{sisa(p.sisa_hari)}</span>}</span>
        </div>
        {peran === 'redteam' ? (
          <div>
            <span className="keterangan">Temuan saya</span>
            <span>{p.temuan_saya || 'Belum ada'}</span>
          </div>
        ) : (
          <div>
            <span className="keterangan">Temuan diterima</span>
            <span>{p.temuan_total ? `${p.temuan_diterima} dari ${p.temuan_total}` : 'Belum ada temuan'}</span>
          </div>
        )}
        {peran === 'redteam' && (
          <p className="aset">
            {Object.entries(p.aset).map(([tipe, n]) => <span className="label" key={tipe}>{tipe.toUpperCase()} {n}</span>)}
            {Object.keys(p.aset).length === 0 && <span className="keterangan">Scope belum disetujui</span>}
          </p>
        )}
        {tugas(p, peran).length > 0 && <p className="tugas"><strong>Perlu Anda kerjakan:</strong> {tugas(p, peran).join(', ')}</p>}
      </a>
    </li>
  )
}

/** Laporan yang menunggu peran ini: PM menyetujui, TW menyusun atau memperbaiki. */
function AntreanLaporan({ proyek, pm }: { proyek: RingkasProyek[]; pm: boolean }) {
  const isi = proyek.flatMap((p): [RingkasProyek, string][] => {
    if (pm) return p.status_laporan === 'diajukan' ? [[p, 'Menunggu persetujuan Anda']] : []
    const n = p.temuan_belum_dilaporkan
    const baru = n > 0 ? `, ${n} temuan baru belum masuk` : ''
    if (p.status_laporan === 'dikembalikan') return [[p, `Dikembalikan PM, perlu diperbaiki${baru}`]]
    if (p.status_laporan === 'draf') return [[p, `Draf belum diajukan${baru}`]]
    if (p.status_laporan === null && n > 0) return [[p, `Bisa dibuat dari ${n} temuan diterima`]]
    if (p.status_laporan === 'disetujui' && n > 0) return [[p, `${n} temuan baru sejak laporan disetujui`]]
    return []
  })
  return (
    <section className="kartu">
      <h2>{pm ? 'Laporan menunggu persetujuan' : 'Antrean laporan'}</h2>
      {isi.length === 0 ? <Kosong judul="Tidak ada laporan yang menunggu" /> : (
        <ul className="antrean">
          {isi.map(([p, ket]) => (
            <li key={p.id}><a href={`#proyek/${p.id}/laporan`}><strong>{p.nama}</strong><span className="keterangan">{ket} · deadline {tanggal(p.deadline)} ({sisa(p.sisa_hari)})</span></a></li>
          ))}
        </ul>
      )}
    </section>
  )
}

const JUDUL: Record<Peran, string> = { pm: 'Semua proyek', redteam: 'Proyek saya', tw: 'Antrean kerja' }

export function DaftarProyek({ peran }: { peran: Peran }) {
  const [proyek, setProyek] = useState<RingkasProyek[]>()
  const [galat, setGalat] = useState('')
  const [ulang, setUlang] = useState(0)
  const pm = peran === 'pm'

  useEffect(() => {
    api<RingkasProyek[]>('/proyek').then(setProyek, (e) => setGalat(pesanGalat(e)))
  }, [ulang])

  const aktif = proyek?.filter((p) => p.status !== 'selesai') ?? []
  const angka: [string, number][] = [
    ['Proyek aktif', aktif.length],
    ['Lewat deadline', aktif.filter((p) => p.sisa_hari < 0).length],
    [`Deadline dalam ${MENDESAK} hari`, aktif.filter((p) => p.sisa_hari >= 0 && p.sisa_hari <= MENDESAK).length],
    ['Perlu Anda kerjakan', aktif.filter((p) => tugas(p, peran).length > 0).length],
    ['Selesai', (proyek?.length ?? 0) - aktif.length],
  ]

  return (
    <>
      <h1>{JUDUL[peran]}</h1>
      {galat && <GagalMuat pesan={galat} onCoba={() => { setGalat(''); setUlang((n) => n + 1) }} />}
      {!proyek && !galat && <Memuat teks="Memuat proyek…" />}
      {proyek?.length === 0 && (
        <Kosong judul="Belum ada proyek">{pm ? 'Buat proyek pertama lewat formulir di bawah.' : 'Proyek muncul di sini setelah PM memasukkan Anda ke tim.'}</Kosong>
      )}
      {!!proyek?.length && (
        <>
          <dl className="angka">{angka.map(([nama, n]) => <div key={nama}><dt>{nama}</dt><dd>{n}</dd></div>)}</dl>
          {peran === 'tw' && <AntreanTemuan proyek={proyek} />}
          {peran !== 'redteam' && <AntreanLaporan proyek={proyek} pm={pm} />}
          {peran !== 'redteam' && <h2>{pm ? 'Status dan deadline' : 'Proyek'}</h2>}
          <ul className="daftar-proyek">{proyek.map((p) => <KartuProyek key={p.id} p={p} peran={peran} />)}</ul>
        </>
      )}
      {pm && proyek && <FormProyek />}
    </>
  )
}
