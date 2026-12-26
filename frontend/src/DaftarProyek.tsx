import { useEffect, useState, type FormEvent } from 'react'
import { api, type ItemScope, type Klien, type Method, type Peran, type Proyek, type RingkasProyek } from './api'
import { AntreanTemuan } from './Antrean'
import { EditorItem } from './ItemScope'
import { GagalMuat, Ikon, Kosong, Lambang, Memuat, StatusProyek } from './komponen'
import { NAMA_METHOD, pesanGalat, tanggal } from './umum'

const KLIEN_BARU = 'baru'

function FormProyek({ onBatal }: { onBatal: () => void }) {
  const [klien, setKlien] = useState<Klien[]>([])
  const [klienId, setKlienId] = useState(KLIEN_BARU)
  const [namaKlien, setNamaKlien] = useState('')
  const [nama, setNama] = useState('')
  const [method, setMethod] = useState<Method>('grey_box')
  const [deadline, setDeadline] = useState('')
  const [isiScope, setIsiScope] = useState(true)
  const [mulai, setMulai] = useState('')
  const [selesai, setSelesai] = useState('')
  const [items, setItems] = useState<ItemScope[]>([{ jenis: 'in_scope', tipe: 'url', nilai: '' }])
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
      const proyek = await api<Proyek>('/proyek', 'POST', { klien_id: id, nama, method, deadline,
        scope: isiScope ? { items, periode_mulai: mulai || null, periode_selesai: selesai || null } : null,
      })
      location.hash = `proyek/${proyek.id}`
    } catch (err) {
      setGalat(pesanGalat(err))
      setMemuat(false)
    }
  }

  return (
    <section className="kartu">
      <h2>Proyek baru</h2>
      <form className="form-proyek" onSubmit={kirim}>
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
        <div className="penuh">
          <h3>Scope</h3>
          <label className="radio"><input type="radio" name="cara-scope" checked={isiScope} onChange={() => setIsiScope(true)} /> Isi sekarang</label>
          <label className="radio"><input type="radio" name="cara-scope" checked={!isiScope} onChange={() => setIsiScope(false)} /> Unggah file .md setelah proyek dibuat, lalu dibaca AI</label>
        </div>
        {isiScope && (
          <>
            <label>Periode mulai<input type="date" value={mulai} onChange={(e) => setMulai(e.target.value)} /></label>
            <label>Periode selesai<input type="date" value={selesai} onChange={(e) => setSelesai(e.target.value)} /></label>
            <div className="penuh">
              <EditorItem items={items} onUbah={setItems} />
              <p className="keterangan">Scope ini langsung berlaku setelah proyek dibuat. Perubahan berikutnya menjadi versi baru.</p>
            </div>
          </>
        )}
        {galat && <p className="galat" role="alert">{galat}</p>}
        <div className="aksi">
          <button type="button" className="sekunder" onClick={onBatal}>Batal</button>
          <button disabled={memuat}>{memuat ? 'Menyimpan…' : 'Buat proyek'}</button>
        </div>
      </form>
    </section>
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

function Deadline({ p, bulan }: { p: RingkasProyek; bulan?: 'short' }) {
  const gaya = p.sisa_hari < 0 ? 'lewat' : p.sisa_hari <= MENDESAK ? 'perlu_perbaikan' : ''
  return <span className="tenggat">{tanggal(p.deadline, bulan)} {p.status !== 'selesai' && <span className={`label ${gaya}`}>{sisa(p.sisa_hari)}</span>}</span>
}

/** Baris ringkas untuk PM dan TW. */
function BarisProyek({ p, peran }: { p: RingkasProyek; peran: Peran }) {
  return (
    <li>
      <a className="proyek" href={`#proyek/${p.id}`}>
        <div className="judul-proyek">
          <Lambang id={p.id} nama={p.nama} />
          <div><strong>{p.nama}</strong><span className="keterangan">{p.klien} · {NAMA_METHOD[p.method]}</span></div>
        </div>
        <div><StatusProyek status={p.status} />{tugas(p, peran).length > 0 && <span className="tugas">{tugas(p, peran).join(', ')}</span>}</div>
        <Deadline p={p} />
        <div className="kemajuan">
          <span>{p.temuan_total ? `${p.temuan_diterima} dari ${p.temuan_total} temuan diterima` : 'Belum ada temuan'}</span>
          {p.temuan_total > 0 && <span className="batang" aria-hidden="true"><span style={{ width: `${(100 * p.temuan_diterima) / p.temuan_total}%` }} /></span>}
        </div>
      </a>
    </li>
  )
}

const NAMA_TIPE: Record<string, string> = { url: 'URL', ip: 'IP', aktivitas: 'Aktivitas' }

/** Kartu untuk Red Team, mengikuti pola daftar program di platform pelaporan celah. */
function KartuProyek({ p }: { p: RingkasProyek }) {
  const aset = Object.entries(p.aset)
  return (
    <li>
      <a className="program" href={`#proyek/${p.id}`}>
        <div className="judul-proyek">
          <Lambang id={p.id} nama={p.nama} />
          <div><strong>{p.nama}</strong><span className="keterangan">{p.klien}</span></div>
        </div>
        <div className="isi-program">
          <p><strong>{NAMA_METHOD[p.method]}</strong><StatusProyek status={p.status} /></p>
          <p className="aset">
            {aset.map(([tipe, n]) => <span key={tipe}>{NAMA_TIPE[tipe] ?? tipe}<b>{n}</b></span>)}
            {aset.length === 0 && <span className="keterangan">Scope belum disetujui</span>}
          </p>
          <dl>
            <div><dt>Deadline</dt><dd><Deadline p={p} bulan="short" /></dd></div>
            <div><dt>Temuan saya</dt><dd>{p.temuan_saya || 'Belum ada'}</dd></div>
          </dl>
          {tugas(p, 'redteam').length > 0 && <p className="tugas">{tugas(p, 'redteam').join(', ')}</p>}
        </div>
        <span className="lihat">Lihat detail</span>
      </a>
    </li>
  )
}

function DaftarProgram({ proyek }: { proyek: RingkasProyek[] }) {
  const [cari, setCari] = useState('')
  const [method, setMethod] = useState('')
  const kata = cari.trim().toLowerCase()
  const cocok = proyek.filter((p) => (!method || p.method === method) && `${p.nama} ${p.klien}`.toLowerCase().includes(kata))
  const bagian: [string, RingkasProyek[]][] = [
    ['Sedang dikerjakan', cocok.filter((p) => p.status !== 'selesai')],
    ['Selesai', cocok.filter((p) => p.status === 'selesai')],
  ]
  return (
    <>
      <div className="cari">
        <label><span className="tersembunyi">Cari proyek</span><Ikon nama="cari" /><input type="search" placeholder="Cari proyek atau klien" value={cari} onChange={(e) => setCari(e.target.value)} /></label>
        <label><span className="tersembunyi">Metode</span>
          <select value={method} onChange={(e) => setMethod(e.target.value)}>
            <option value="">Semua metode</option>
            {Object.entries(NAMA_METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
      </div>
      {cocok.length === 0 && <Kosong judul="Tidak ada proyek yang cocok">Ubah kata pencarian atau pilih semua metode.</Kosong>}
      {bagian.map(([judul, isi]) => isi.length > 0 && (
        <section key={judul}>
          <h2>{judul}</h2>
          <ul className="grid-program">{isi.map((p) => <KartuProyek key={p.id} p={p} />)}</ul>
        </section>
      ))}
    </>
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
    if (p.status_laporan === null && n > 0) return [[p, `Bisa dibuat dari ${n} temuan yang dikirim`]]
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
  const [membuat, setMembuat] = useState(false)

  useEffect(() => {
    api<RingkasProyek[]>('/proyek').then(setProyek, (e) => setGalat(pesanGalat(e)))
  }, [ulang])

  const aktif = proyek?.filter((p) => p.status !== 'selesai') ?? []
  const angka: [string, number, string?][] = [
    ['Proyek aktif', aktif.length],
    ['Lewat deadline', aktif.filter((p) => p.sisa_hari < 0).length, 'lewat'],
    [`Deadline dalam ${MENDESAK} hari`, aktif.filter((p) => p.sisa_hari >= 0 && p.sisa_hari <= MENDESAK).length],
    ['Perlu Anda kerjakan', aktif.filter((p) => tugas(p, peran).length > 0).length, 'perlu'],
    ['Selesai', (proyek?.length ?? 0) - aktif.length],
  ]

  return (
    <>
      <div className="kepala">
        <h1>{JUDUL[peran]}</h1>
        {pm && proyek && !membuat && <button onClick={() => setMembuat(true)}>Proyek baru</button>}
      </div>
      {membuat && <FormProyek onBatal={() => setMembuat(false)} />}
      {galat && <GagalMuat pesan={galat} onCoba={() => { setGalat(''); setUlang((n) => n + 1) }} />}
      {!proyek && !galat && <Memuat teks="Memuat proyek…" />}
      {proyek?.length === 0 && (
        <Kosong judul="Belum ada proyek">{pm ? 'Buat proyek pertama lewat tombol Proyek baru.' : 'Proyek muncul di sini setelah PM memasukkan Anda ke tim.'}</Kosong>
      )}
      {!!proyek?.length && (
        <>
          <dl className="angka">{angka.map(([nama, n, gaya]) => <div key={nama} className={n ? gaya : undefined}><dt>{nama}</dt><dd>{n}</dd></div>)}</dl>
          {peran === 'redteam' ? <DaftarProgram proyek={proyek} /> : (
            <>
              <div className={pm ? undefined : 'dua-antrean'}>
                {!pm && <AntreanTemuan proyek={proyek} />}
                <AntreanLaporan proyek={proyek} pm={pm} />
              </div>
              <section className="kartu">
                <h2>{pm ? 'Status dan deadline' : 'Proyek'}</h2>
                <ul className="daftar-proyek">{proyek.map((p) => <BarisProyek key={p.id} p={p} peran={peran} />)}</ul>
              </section>
            </>
          )}
        </>
      )}
    </>
  )
}
