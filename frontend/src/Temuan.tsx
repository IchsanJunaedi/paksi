import { useEffect, useState, type FormEvent } from 'react'
import { api, GalatApi, type IsiTemuan, type PenolakanScope, type Peran, type Scope, type Severity, type Temuan } from './api'
import { GagalMuat, Kosong, Memuat, PilihFile } from './komponen'
import { pesanGalat } from './umum'

const STATUS: Record<Temuan['status'], string> = {
  draft: 'Belum dikirim', dikirim: 'Menunggu pemeriksaan', perlu_perbaikan: 'Perlu perbaikan', diterima: 'Diterima',
}
const SEVERITY: Severity[] = ['critical', 'high', 'medium', 'low', 'info']
const KOSONG: IsiTemuan = { judul: '', target: '', deskripsi: '', langkah: '', dampak: '', severity: null }

function Penolakan({ data }: { data: PenolakanScope }) {
  return (
    <div className="galat" role="alert">
      <strong>{data.pesan}</strong>
      {data.aturan.length > 0 && (
        <>
          <p>Aturan scope versi {data.scope_versi} yang berlaku:</p>
          <ul>{data.aturan.map((a, n) => <li key={n}>{a.jenis === 'dilarang' ? 'Dilarang' : 'Boleh diuji'}: {a.nilai} ({a.tipe})</li>)}</ul>
        </>
      )}
    </div>
  )
}

function Galat({ e }: { e: unknown }) {
  if (!e) return null
  if (e instanceof GalatApi && e.penolakan) return <Penolakan data={e.penolakan} />
  return <p className="galat" role="alert">{pesanGalat(e)}</p>
}

function FormTemuan({ awal, tombol, scope, onSimpan, onBatal }: {
  awal: IsiTemuan; tombol: string; scope: Scope; onSimpan: (isi: IsiTemuan) => Promise<void>; onBatal: () => void
}) {
  const [isi, setIsi] = useState<IsiTemuan>({
    judul: awal.judul, target: awal.target, deskripsi: awal.deskripsi, langkah: awal.langkah, dampak: awal.dampak, severity: awal.severity,
  })
  const [galat, setGalat] = useState<unknown>()
  const [sibuk, setSibuk] = useState(false)
  const ubah = (baru: Partial<IsiTemuan>) => setIsi({ ...isi, ...baru })
  const aktivitas = scope.items.filter((i) => i.jenis === 'dilarang' && i.tipe === 'aktivitas')

  async function kirim(e: FormEvent) {
    e.preventDefault()
    setGalat(undefined)
    setSibuk(true)
    try {
      await onSimpan(isi)
    } catch (err) {
      setGalat(err)
      setSibuk(false)
    }
  }

  return (
    <form onSubmit={kirim}>
      {aktivitas.length > 0 && <p className="peringatan">Aktivitas yang dilarang: {aktivitas.map((a) => a.nilai).join('; ')}.</p>}
      <label>Judul<input required maxLength={300} value={isi.judul} onChange={(e) => ubah({ judul: e.target.value })} /></label>
      <label>Target<input required maxLength={300} placeholder="https://…" value={isi.target} onChange={(e) => ubah({ target: e.target.value })} /></label>
      <label>Deskripsi<textarea rows={3} maxLength={20000} value={isi.deskripsi} onChange={(e) => ubah({ deskripsi: e.target.value })} /></label>
      <label>Langkah reproduksi<textarea rows={4} maxLength={20000} value={isi.langkah} onChange={(e) => ubah({ langkah: e.target.value })} /></label>
      <label>Dampak (opsional)<textarea rows={2} maxLength={20000} value={isi.dampak} onChange={(e) => ubah({ dampak: e.target.value })} /></label>
      <label>
        Severity usulan
        <select value={isi.severity ?? ''} onChange={(e) => ubah({ severity: (e.target.value || null) as Severity | null })}>
          <option value="">Belum dipilih</option>
          {SEVERITY.map((s) => <option key={s}>{s}</option>)}
        </select>
      </label>
      <Galat e={galat} />
      <div className="aksi">
        <button type="button" className="sekunder" onClick={onBatal}>Batal</button>
        <button disabled={sibuk}>{sibuk ? 'Menyimpan…' : tombol}</button>
      </div>
    </form>
  )
}

function KartuTemuan({ temuan: t, peran, scope, onUbah }: { temuan: Temuan; peran: Peran; scope: Scope; onUbah: (t: Temuan) => void }) {
  const [mengubah, setMengubah] = useState(false)
  const [galat, setGalat] = useState<unknown>()
  const [info, setInfo] = useState('')
  const [sibuk, setSibuk] = useState('')
  const [file, setFile] = useState<File>()
  const [keterangan, setKeterangan] = useState('')
  const [alasan, setAlasan] = useState('')
  const bisaDiubah = peran === 'redteam' && t.status !== 'dikirim'
  const bisaDiterima = peran === 'tw' && (t.status === 'dikirim' || t.status === 'perlu_perbaikan')
  const bisaDikembalikan = peran === 'tw' && (t.status === 'dikirim' || t.status === 'diterima')

  async function jalankan(label: string, aksi: () => Promise<Temuan>) {
    setGalat(undefined)
    setInfo('')
    setSibuk(label)
    try {
      onUbah(await aksi())
      return true
    } catch (e) {
      setGalat(e)
      return false
    } finally {
      setSibuk('')
    }
  }

  const kirim = () => jalankan('AI sedang memeriksa temuan. Biasanya kurang dari satu menit…', async () => {
    const r = await api<{ ai_pesan: string | null; temuan: Temuan }>(`/temuan/${t.id}/kirim`, 'POST')
    setInfo(r.ai_pesan ? `${r.ai_pesan} Temuan sudah terkirim dan akan diperiksa manual oleh Technical Writer.` : 'Pemeriksaan AI selesai.')
    return r.temuan
  })

  async function unggah(e: FormEvent) {
    e.preventDefault()
    if (!file) return
    const data = new FormData()
    data.append('file', file)
    data.append('keterangan', keterangan)
    if (await jalankan('Mengunggah…', () => api(`/temuan/${t.id}/evidence`, 'POST', data))) {
      setFile(undefined)
      setKeterangan('')
    }
  }

  return (
    <details className="temuan">
      <summary>
        #{t.id} {t.judul} <span className={`label ${t.status}`}>{STATUS[t.status]}</span>
        {t.di_luar_scope && <span className="label perlu_perbaikan">Di luar scope</span>}
      </summary>
      {t.penolakan_scope && <Penolakan data={t.penolakan_scope} />}
      {t.komentar.length > 0 && (
        <div className="peringatan">
          <strong>Alasan dikembalikan</strong>
          <ul>{t.komentar.map((k) => <li key={k.id}>{k.penulis}, {new Date(k.dibuat_pada).toLocaleString('id-ID')}: {k.isi}</li>)}</ul>
        </div>
      )}
      {mengubah && bisaDiubah ? (
        <FormTemuan
          awal={t} tombol="Simpan temuan" scope={scope} onBatal={() => setMengubah(false)}
          onSimpan={async (isi) => { onUbah(await api<Temuan>(`/temuan/${t.id}`, 'PUT', isi)); setMengubah(false) }}
        />
      ) : (
        <>
          <dl className="isi">
            <dt>Target</dt><dd>{t.target}</dd>
            <dt>Severity usulan</dt><dd>{t.severity ?? 'Belum dipilih'}</dd>
            <dt>Deskripsi</dt><dd>{t.deskripsi || 'Kosong'}</dd>
            <dt>Langkah reproduksi</dt><dd>{t.langkah || 'Kosong'}</dd>
            <dt>Dampak</dt><dd>{t.dampak || 'Kosong'}</dd>
            <dt>Dibuat oleh</dt><dd>{t.pembuat}</dd>
          </dl>
          <h3>Evidence</h3>
          {t.evidence.length === 0 ? <p>Belum ada evidence.</p> : (
            <ul>{t.evidence.map((e) => <li key={e.id}><a href={`/api/evidence/${e.id}`} download>{e.nama_file}</a>{e.keterangan && `: ${e.keterangan}`}</li>)}</ul>
          )}
          {bisaDiubah && t.status === 'diterima' && <p className="peringatan">Temuan ini sudah diterima. Kalau isi atau evidence diubah, temuan harus dikirim dan diperiksa ulang.</p>}
          {bisaDiubah && (
            <form onSubmit={unggah}>
              <PilihFile label="Pilih file evidence" accept=".png,.jpg,.jpeg,.pdf,.txt" file={file} disabled={!!sibuk} onPilih={setFile} />
              <p className="keterangan">PNG, JPG, PDF, atau TXT, maksimal 5 MB.</p>
              <label>Keterangan<input maxLength={1000} value={keterangan} onChange={(e) => setKeterangan(e.target.value)} /></label>
              <button className="sekunder" disabled={!!sibuk || !file}>Tambah evidence</button>
            </form>
          )}
          <Galat e={galat} />
          <div aria-live="polite">
            {sibuk && <Memuat teks={sibuk} />}
            {info && <p className="info">{info}</p>}
          </div>
          {bisaDiubah && (
            <div className="aksi">
              <button className="sekunder" disabled={!!sibuk} onClick={() => setMengubah(true)}>Ubah temuan</button>
              {t.status !== 'diterima' && <button disabled={!!sibuk} onClick={kirim}>Kirim temuan</button>}
            </div>
          )}
          {bisaDikembalikan && (
            <form onSubmit={async (e) => {
              e.preventDefault()
              if (await jalankan('Menyimpan…', () => api(`/temuan/${t.id}/kembalikan`, 'POST', { alasan }))) setAlasan('')
            }}>
              <label>Alasan pengembalian<textarea rows={2} required minLength={5} maxLength={2000} value={alasan} onChange={(e) => setAlasan(e.target.value)} /></label>
              <button className="sekunder" disabled={!!sibuk}>Kembalikan ke Red Team</button>
            </form>
          )}
          {bisaDiterima && <button className="terima" disabled={!!sibuk} onClick={() => jalankan('Menyimpan…', () => api(`/temuan/${t.id}/terima`, 'POST'))}>Terima temuan</button>}
        </>
      )}
    </details>
  )
}

export function DaftarTemuan({ proyekId, peran, scope, segarkan, onBerubah }: {
  proyekId: number; peran: Peran; scope: Scope; segarkan: number; onBerubah: () => void
}) {
  const [daftar, setDaftar] = useState<Temuan[]>()
  const [galat, setGalat] = useState<unknown>()
  const [membuat, setMembuat] = useState(false)
  const [ulang, setUlang] = useState(0)

  useEffect(() => {
    api<Temuan[]>(`/proyek/${proyekId}/temuan`).then(setDaftar, setGalat)
  }, [proyekId, segarkan, ulang])

  return (
    <section className="kartu">
      <h2>Temuan</h2>
      {!!galat && <GagalMuat pesan={pesanGalat(galat)} onCoba={() => { setGalat(undefined); setUlang((n) => n + 1) }} />}
      {!daftar && !galat && <Memuat teks="Memuat temuan…" />}
      {daftar?.length === 0 && !membuat && <Kosong judul="Belum ada temuan">{peran === 'redteam' ? 'Catat temuan pertama, lampirkan evidence, lalu kirim untuk diperiksa.' : 'Temuan muncul di sini setelah dibuat Red Team.'}</Kosong>}
      {daftar?.map((t) => (
        <KartuTemuan key={t.id} temuan={t} peran={peran} scope={scope} onUbah={(baru) => { setDaftar((d) => d?.map((x) => (x.id === baru.id ? baru : x))); onBerubah() }} />
      ))}
      {peran === 'redteam' && daftar && (membuat ? (
        <FormTemuan
          awal={KOSONG} tombol="Simpan temuan" scope={scope} onBatal={() => setMembuat(false)}
          onSimpan={async (isi) => {
            const baru = await api<Temuan>(`/proyek/${proyekId}/temuan`, 'POST', isi)
            setDaftar((d) => [...(d ?? []), baru])
            setMembuat(false)
          }}
        />
      ) : <button onClick={() => setMembuat(true)}>Buat temuan</button>)}
    </section>
  )
}
