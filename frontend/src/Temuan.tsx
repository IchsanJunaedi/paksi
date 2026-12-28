import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { api, GalatApi, type IsiTemuan, type ItemScope, type PenolakanScope, type Pengguna, type Peran, type Scope, type Severity, type Temuan } from './api'
import { PilihCvss } from './Cvss'
import { DaftarEvidence } from './Evidence'
import { FormRetest, RiwayatRetest, StatusRetest } from './Retest'
import { GagalMuat, Kosong, LabelSeverity, Memuat, PilihFile } from './komponen'
import { NAMA_PERAN, NAMA_SEVERITY, pesanGalat } from './umum'

const STATUS: Record<Temuan['status'], string> = {
  draft: 'Belum dikirim', dikirim: 'Menunggu pemeriksaan', perlu_perbaikan: 'Perlu perbaikan', diterima: 'Diterima',
}
const SEVERITY: Severity[] = ['critical', 'high', 'medium', 'low', 'info']
const KOSONG: IsiTemuan = { judul: '', target: '', deskripsi: '', langkah: '', dampak: '', saran: '', cvss_vektor: null, severity: null }

const MEMERIKSA = 'AI sedang memeriksa temuan. Biasanya kurang dari satu menit…'
const EKSTENSI = '.png,.jpg,.jpeg,.pdf,.txt'
type Bukti = { file: File; keterangan: string }
const MAKS_BUKTI = 10

function kirimEvidence(id: number, file: File, keterangan: string) {
  const data = new FormData()
  data.append('file', file)
  data.append('keterangan', keterangan)
  return api<Temuan>(`/temuan/${id}/evidence`, 'POST', data)
}

async function kirimTemuan(id: number) {
  const r = await api<{ ai_pesan: string | null; temuan: Temuan }>(`/temuan/${id}/kirim`, 'POST')
  const info = r.ai_pesan ? `${r.ai_pesan} Temuan sudah terkirim dan akan diperiksa manual oleh Technical Writer.`
    : r.temuan.status === 'diterima' ? 'Pemeriksaan AI selesai. Temuan diterima.'
    : 'Pemeriksaan AI selesai. Temuan perlu diperbaiki; alasannya ada di temuan ini.'
  return { temuan: r.temuan, info }
}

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

const punyaEndpoint = (i: ItemScope) => ['url', 'domain', 'ip'].includes(i.tipe) && !i.nilai.includes('*')
const akar = (i: ItemScope) => i.nilai.trim().replace(/\/+$/, '')
const cocokAkar = (i: ItemScope, target: string) => target === i.nilai || target === akar(i) || target.startsWith(`${akar(i)}/`)

/** Aset dipilih dari scope yang disetujui PM, lalu ditambah endpoint. Aset bebas (wildcard, rentang IP) ditulis lengkap. */
function PilihTarget({ awal, scope, onUbah }: { awal: string; scope: Scope; onUbah: (target: string) => void }) {
  const aset = scope.items.filter((i) => i.jenis === 'in_scope' && i.tipe !== 'aktivitas')
  const [pilihan, setPilihan] = useState(() => {
    const cocok = aset.map((i, n) => [i, n] as const).filter(([i]) => awal && cocokAkar(i, awal)).sort((a, b) => b[0].nilai.length - a[0].nilai.length)[0]
    if (cocok) return cocok[1]
    return awal ? Math.max(aset.findIndex((i) => !punyaEndpoint(i) && i.tipe !== 'aplikasi'), -1) : aset.length === 1 ? 0 : -1
  })
  const item = aset[pilihan]
  const [isi, setIsi] = useState(() => (item && punyaEndpoint(item) ? awal.slice(akar(item).length).replace(/^\//, '') : awal))

  function atur(n: number, teks: string) {
    setPilihan(n)
    setIsi(teks)
    const i = aset[n]
    if (!i) onUbah(teks)
    else if (i.tipe === 'aplikasi') onUbah(i.nilai)
    else if (punyaEndpoint(i)) onUbah(teks.trim() ? `${akar(i)}/${teks.trim().replace(/^\/+/, '')}` : i.nilai)
    else onUbah(teks)
  }

  return (
    <div className="dua">
      <label>Aset
        <select required value={pilihan < 0 ? '' : pilihan} onChange={(e) => atur(e.target.value === '' ? -1 : Number(e.target.value), '')}>
          <option value="">Pilih dari scope</option>
          {aset.map((i, n) => <option key={n} value={n}>{i.nilai}</option>)}
        </select>
      </label>
      {item && punyaEndpoint(item) && <label>Endpoint (opsional)<input maxLength={250} placeholder="login atau api/v1/pesanan" value={isi} onChange={(e) => atur(pilihan, e.target.value)} /></label>}
      {item && !punyaEndpoint(item) && item.tipe !== 'aplikasi' && <label>Alamat lengkap<input required maxLength={300} value={isi} onChange={(e) => atur(pilihan, e.target.value)} /></label>}
    </div>
  )
}

function Langkah({ judul, ket, children }: { judul: string; ket?: string; children: ReactNode }) {
  return <section className="langkah"><h4>{judul}</h4>{ket && <p className="keterangan">{ket}</p>}{children}</section>
}

function FormTemuan({ awal, tombol, scope, baru = false, onSimpan, onBatal }: {
  awal: IsiTemuan; tombol: string; scope: Scope; baru?: boolean
  onSimpan: (isi: IsiTemuan, bukti: Bukti[], langsungKirim: boolean) => Promise<void>; onBatal: () => void
}) {
  const [bukti, setBukti] = useState<Bukti[]>([])
  const [isi, setIsi] = useState<IsiTemuan>({
    judul: awal.judul, target: awal.target, deskripsi: awal.deskripsi, langkah: awal.langkah, dampak: awal.dampak, saran: awal.saran,
    cvss_vektor: awal.cvss_vektor, severity: awal.severity,
  })
  // Satu aset di scope langsung terpilih, jadi targetnya juga harus terisi.
  const target = isi.target || (scope.items.filter((i) => i.jenis === 'in_scope' && i.tipe !== 'aktivitas').length === 1 ? scope.items.find((i) => i.jenis === 'in_scope' && (punyaEndpoint(i) || i.tipe === 'aplikasi'))?.nilai ?? '' : '')
  const [galat, setGalat] = useState<unknown>()
  const [sibuk, setSibuk] = useState(false)
  const ubah = (baru: Partial<IsiTemuan>) => setIsi({ ...isi, ...baru })
  const aktivitas = scope.items.filter((i) => i.jenis === 'dilarang' && i.tipe === 'aktivitas')

  async function kirim(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const langsungKirim = ((e.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null)?.value === 'kirim'
    if (langsungKirim && !bukti.length) return setGalat(new Error('Lampirkan minimal satu evidence sebelum mengirim, atau simpan sebagai draf.'))
    setGalat(undefined)
    setSibuk(true)
    try {
      await onSimpan({ ...isi, target }, bukti, langsungKirim)
    } catch (err) {
      setGalat(err)
      setSibuk(false)
    }
  }

  return (
    <form onSubmit={kirim}>
      {aktivitas.length > 0 && <p className="peringatan">Aktivitas yang dilarang: {aktivitas.map((a) => a.nilai).join('; ')}.</p>}
      <Langkah judul="Target" ket="Daftar ini berasal dari scope yang disetujui PM.">
        <PilihTarget awal={awal.target} scope={scope} onUbah={(t) => ubah({ target: t })} />
      </Langkah>
      <Langkah judul="Tingkat keparahan (CVSS 4.0)">
        <PilihCvss awal={awal.cvss_vektor} onUbah={(v) => ubah({ cvss_vektor: v })} />
        {!isi.cvss_vektor && (
          <label>
            Severity, kalau CVSS belum dihitung
            <select value={isi.severity ?? ''} onChange={(e) => ubah({ severity: (e.target.value || null) as Severity | null })}>
              <option value="">Belum dipilih</option>
              {SEVERITY.map((s) => <option key={s} value={s}>{NAMA_SEVERITY[s]}</option>)}
            </select>
          </label>
        )}
      </Langkah>
      <Langkah judul="Bukti kelemahan">
        <label>Judul<input required maxLength={300} placeholder="Jenis kelemahan dan lokasinya" value={isi.judul} onChange={(e) => ubah({ judul: e.target.value })} /></label>
        <label>Deskripsi<textarea rows={4} maxLength={20000} placeholder="Kelemahan apa yang ada dan mengapa terjadi" value={isi.deskripsi} onChange={(e) => ubah({ deskripsi: e.target.value })} /></label>
        <label>Langkah reproduksi<textarea rows={5} maxLength={20000} placeholder="1. Buka halaman…" value={isi.langkah} onChange={(e) => ubah({ langkah: e.target.value })} /></label>
        <label>Impact<textarea rows={3} maxLength={20000} placeholder="Akibatnya bagi sistem, data, atau bisnis klien" value={isi.dampak} onChange={(e) => ubah({ dampak: e.target.value })} /></label>
        <label>Saran perbaikan<textarea rows={3} maxLength={20000} placeholder="Tindakan yang perlu dilakukan klien" value={isi.saran} onChange={(e) => ubah({ saran: e.target.value })} /></label>
      </Langkah>
      {baru && (
        <Langkah judul="Attachment" ket="PNG, JPG, PDF, atau TXT, maksimal 5 MB per file dan 10 file.">
          {bukti.map((b, n) => (
            <div className="baris-bukti" key={n}>
              <span>{b.file.name}</span>
              <input aria-label={`Keterangan ${b.file.name}`} placeholder="Keterangan gambar" maxLength={1000} value={b.keterangan} onChange={(e) => setBukti(bukti.map((x, m) => (m === n ? { ...x, keterangan: e.target.value } : x)))} />
              <button type="button" className="sekunder" aria-label={`Hapus ${b.file.name}`} onClick={() => setBukti(bukti.filter((_, m) => m !== n))}>Hapus</button>
            </div>
          ))}
          <PilihFile label="Tambah file" accept={EKSTENSI} disabled={sibuk || bukti.length >= MAKS_BUKTI} onPilih={(file) => { setBukti([...bukti, { file, keterangan: '' }]); setGalat(undefined) }} />
        </Langkah>
      )}
      <Galat e={galat} />
      <div className="aksi">
        <button type="button" className="sekunder" onClick={onBatal}>Batal</button>
        <button className={baru ? 'sekunder' : ''} disabled={sibuk}>{sibuk ? 'Menyimpan…' : tombol}</button>
        {baru && <button value="kirim" disabled={sibuk}>Kirim temuan</button>}
      </div>
    </form>
  )
}

function KartuTemuan({ temuan: t, peran, scope, buka, onUbah }: {
  temuan: Temuan; peran: Peran; scope: Scope; buka: boolean; onUbah: (t: Temuan) => void
}) {
  const kartu = useRef<HTMLDetailsElement>(null)
  useEffect(() => {
    if (!buka || !kartu.current) return
    kartu.current.open = true
    kartu.current.scrollIntoView()
  }, [buka])
  const [mengubah, setMengubah] = useState(false)
  const [mencatat, setMencatat] = useState(false)
  const [balasan, setBalasan] = useState('')
  const rt = peran === 'redteam'
  const retest = t.retest ?? []
  const alasanTerakhir = t.komentar.findLast((k) => k.jenis !== 'balasan')
  const [galat, setGalat] = useState<unknown>()
  const [info, setInfo] = useState('')
  const [sibuk, setSibuk] = useState('')
  const [file, setFile] = useState<File>()
  const [keterangan, setKeterangan] = useState('')
  const [alasan, setAlasan] = useState('')
  const bisaDiubah = peran === 'redteam' && t.status !== 'dikirim'
  const bisaDiterima = peran === 'tw' && (t.status === 'dikirim' || t.status === 'perlu_perbaikan')
  const bisaDikembalikan = peran === 'tw' && (t.status === 'dikirim' || t.status === 'diterima' || (t.status === 'perlu_perbaikan' && t.terkirim))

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

  const kirim = () => jalankan(MEMERIKSA, async () => {
    const r = await kirimTemuan(t.id)
    setInfo(r.info)
    return r.temuan
  })

  async function unggah(e: FormEvent) {
    e.preventDefault()
    if (!file) return
    if (await jalankan('Mengunggah…', () => kirimEvidence(t.id, file, keterangan))) {
      setFile(undefined)
      setKeterangan('')
    }
  }

  return (
    <details className="temuan" ref={kartu}>
      <summary>
        <span className="judul-temuan">#{t.id} {t.judul}</span> <LabelSeverity nilai={t.severity} /> <span className={`label ${t.status}`}>{STATUS[t.status]}</span>
        {t.di_luar_scope && <span className="label perlu_perbaikan">Di luar scope</span>}
        <StatusRetest retest={retest} />
        {t.komentar.length > 0 && <span className="keterangan">{t.komentar.length} komentar</span>}
      </summary>
      {t.penolakan_scope && <Penolakan data={t.penolakan_scope} />}
      {t.status === 'perlu_perbaikan' && alasanTerakhir && (
        <div className="peringatan"><strong>Dikembalikan {alasanTerakhir.penulis}</strong><p>{alasanTerakhir.isi}</p></div>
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
            <dt>Severity</dt><dd>{t.severity ? NAMA_SEVERITY[t.severity] : 'Belum dipilih'}{t.cvss_skor != null && `, CVSS 4.0: ${t.cvss_skor.toFixed(1)} (${t.cvss_vektor})`}</dd>
            <dt>Deskripsi</dt><dd>{t.deskripsi || 'Kosong'}</dd>
            <dt>Langkah reproduksi</dt><dd>{t.langkah || 'Kosong'}</dd>
            <dt>Impact</dt><dd>{t.dampak || 'Kosong'}</dd>
            <dt>Saran perbaikan</dt><dd>{t.saran || 'Kosong'}</dd>
            <dt>Dibuat oleh</dt><dd>{t.pembuat}</dd>
          </dl>
          <h3>Evidence</h3>
          {t.evidence.length === 0 ? <p>Belum ada evidence.</p> : (
            <DaftarEvidence daftar={t.evidence} disabled={!!sibuk} onHapus={bisaDiubah ? (e) => jalankan('Menghapus…', () => api(`/evidence/${e.id}`, 'DELETE')) : undefined} />
          )}
          {bisaDiubah && t.status === 'diterima' && <p className="peringatan">Temuan ini sudah diterima. Kalau isi atau evidence diubah, temuan harus dikirim dan diperiksa ulang.</p>}
          {bisaDiubah && (
            <form onSubmit={unggah}>
              <PilihFile label="Pilih file evidence" accept={EKSTENSI} file={file} disabled={!!sibuk} onPilih={setFile} />
              <p className="keterangan">PNG, JPG, PDF, atau TXT, maksimal 5 MB.</p>
              <label>Keterangan<input maxLength={1000} value={keterangan} onChange={(e) => setKeterangan(e.target.value)} /></label>
              <button className="sekunder" disabled={!!sibuk || !file}>Tambah evidence</button>
            </form>
          )}
          {(retest.length > 0 || (rt && t.status === 'diterima')) && <h3>Retest</h3>}
          <RiwayatRetest retest={retest} />
          {rt && t.status === 'diterima' && !t.di_luar_scope && (mencatat
            ? <FormRetest temuanId={t.id} accept={EKSTENSI} onBatal={() => setMencatat(false)} onSimpan={(baru) => { onUbah(baru); setMencatat(false) }} />
            : <button className="sekunder" disabled={!!sibuk} onClick={() => setMencatat(true)}>Catat hasil retest</button>)}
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
          <section className="diskusi">
            <h3>Komentar</h3>
            {t.komentar.length > 0 && (
              <ol>{t.komentar.map((k) => (
                <li key={k.id}>
                  <p><strong>{k.penulis}</strong> <span className="keterangan">{k.peran ? `${NAMA_PERAN[k.peran]}, ` : ''}{new Date(k.dibuat_pada).toLocaleString('id-ID')}</span>{k.jenis === 'alasan' && <span className="label perlu_perbaikan">Alasan dikembalikan</span>}</p>
                  <p className="catatan">{k.isi}</p>
                </li>
              ))}</ol>
            )}
            <form onSubmit={async (e) => {
              e.preventDefault()
              if (await jalankan('Mengirim komentar…', () => api(`/temuan/${t.id}/komentar`, 'POST', { isi: balasan }))) setBalasan('')
            }}>
              <label>Tulis komentar<textarea rows={2} required maxLength={2000} value={balasan} onChange={(e) => setBalasan(e.target.value)} /></label>
              <button className="sekunder" disabled={!!sibuk || !balasan.trim()}>Kirim komentar</button>
            </form>
          </section>
        </>
      )}
    </details>
  )
}

export function DaftarTemuan({ proyekId, pengguna, scope, fokusId, membuat, setMembuat, segarkan, onBerubah }: {
  proyekId: number; pengguna: Pengguna; scope: Scope; fokusId: number | null
  membuat: boolean; setMembuat: (m: boolean) => void; segarkan: number; onBerubah: () => void
}) {
  const peran = pengguna.peran
  const rt = peran === 'redteam'
  const [daftar, setDaftar] = useState<Temuan[]>()
  const [galat, setGalat] = useState<unknown>()
  const [ulang, setUlang] = useState(0)
  const [hanyaSaya, setHanyaSaya] = useState(rt)
  const [proses, setProses] = useState('')
  const [hasil, setHasil] = useState<{ id: number; info?: string; galat?: string }>()
  const form = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api<Temuan[]>(`/proyek/${proyekId}/temuan`).then(setDaftar, setGalat)
  }, [proyekId, segarkan, ulang])
  const siap = !!daftar
  useEffect(() => { if (membuat && siap) form.current?.scrollIntoView() }, [membuat, siap])

  const ganti = (baru: Temuan) => setDaftar((d) => d?.map((x) => (x.id === baru.id ? baru : x)))

  /** Draf disimpan lebih dulu, jadi isian tidak hilang kalau unggah atau kirim gagal. */
  async function simpanBaru(isi: IsiTemuan, bukti: Bukti[], langsungKirim: boolean) {
    const baru = await api<Temuan>(`/proyek/${proyekId}/temuan`, 'POST', isi)
    setDaftar((d) => [...(d ?? []), baru])
    setMembuat(false)
    try {
      for (const [n, b] of bukti.entries()) {
        setProses(`Mengunggah file ${n + 1} dari ${bukti.length}…`)
        ganti(await kirimEvidence(baru.id, b.file, b.keterangan))
      }
      if (langsungKirim) {
        setProses(MEMERIKSA)
        const r = await kirimTemuan(baru.id)
        ganti(r.temuan)
        setHasil({ id: baru.id, info: r.info })
      } else setHasil({ id: baru.id, info: 'Draf tersimpan. Kirim kalau sudah lengkap.' })
    } catch (e) {
      setHasil({ id: baru.id, galat: `Temuan tersimpan sebagai draf, tetapi belum terkirim. ${pesanGalat(e)}` })
    } finally {
      setProses('')
      onBerubah()
    }
  }

  const tampil = hanyaSaya ? daftar?.filter((t) => t.dibuat_oleh === pengguna.id || t.id === fokusId) : daftar

  return (
    <section className="kartu">
      <h2>{hanyaSaya ? 'Temuan saya' : 'Temuan'}</h2>
      {rt && !!daftar?.length && (
        <label className="radio"><input type="checkbox" checked={!hanyaSaya} onChange={(e) => setHanyaSaya(!e.target.checked)} /> Tampilkan temuan seluruh tim</label>
      )}
      {!!galat && <GagalMuat pesan={pesanGalat(galat)} onCoba={() => { setGalat(undefined); setUlang((n) => n + 1) }} />}
      {!daftar && !galat && <Memuat teks="Memuat temuan…" />}
      {tampil?.length === 0 && !membuat && <Kosong judul="Belum ada temuan">{rt ? 'Tekan "Kirim temuan", isi langkah reproduksi, dan lampirkan evidence.' : 'Temuan muncul di sini setelah dibuat Red Team.'}</Kosong>}
      {tampil?.map((t) => (
        <KartuTemuan key={t.id} temuan={t} peran={peran} scope={scope} buka={t.id === fokusId || t.id === hasil?.id} onUbah={(baru) => { ganti(baru); setHasil(undefined); onBerubah() }} />
      ))}
      <div aria-live="polite">
        {proses && <Memuat teks={proses} />}
        {hasil && <p className={hasil.galat ? 'galat' : 'info'}>Temuan #{hasil.id}: {hasil.galat ?? hasil.info}</p>}
      </div>
      {rt && membuat && daftar && (
        <div ref={form} className="form-baru">
          <h3>Kirim temuan baru</h3>
          <FormTemuan awal={KOSONG} tombol="Simpan draf" scope={scope} baru onBatal={() => setMembuat(false)} onSimpan={simpanBaru} />
        </div>
      )}
    </section>
  )
}
