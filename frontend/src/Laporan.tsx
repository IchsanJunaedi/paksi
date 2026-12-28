import { Fragment, useEffect, useRef, useState, type ReactNode } from 'react'
import { api, type Laporan, type Peran } from './api'
import { GagalMuat, Kosong, Memuat } from './komponen'
import { NAMA_SEVERITY, pesanGalat } from './umum'

type Jenis = Laporan['jenis']
const JENIS: [Jenis, string, string][] = [
  ['pretest', 'Pretest', 'Temuan awal sebelum diperbaiki klien.'],
  ['retest', 'Retest', 'Hasil uji ulang sejauh ini. Butuh minimal satu hasil retest dari Red Team.'],
  ['final', 'Final', 'Kondisi akhir. Bisa dibuat setelah pretest, setelah retest, atau langsung.'],
]
const STATUS: Record<Laporan['status'], string> = { draf: 'Draf', diajukan: 'Menunggu PM', dikembalikan: 'Dikembalikan', disetujui: 'Disetujui' }

const polos = (t: string) => t.replace(/\\([\\*#|!])/g, '$1')
const tebal = (t: string): ReactNode =>
  t.split(/(?<!\\)\*\*/).map((p, n) => (n % 2 ? <strong key={n}>{polos(p)}</strong> : <Fragment key={n}>{polos(p)}</Fragment>))
const sel = (b: string) => b.trim().replace(/^\|/, '').replace(/\|$/, '').split(/(?<!\\)\|/).map((s) => s.trim())

const TINGKAT = ['critical', 'high', 'medium', 'low', 'info'] as const

function Grafik({ jumlah }: { jumlah: number[] }) {
  const maks = Math.max(...jumlah, 1)
  return (
    <dl className="grafik">
      {TINGKAT.map((t, n) => <div key={t}><dt>{NAMA_SEVERITY[t]}</dt><dd><span className={`batang-${t}`} style={{ width: `${(85 * (jumlah[n] ?? 0)) / maks}%` }} />{jumlah[n] ?? 0}</dd></div>)}
    </dl>
  )
}

/** Bentuk Markdown yang dikenal sama dengan backend/app/markdown_laporan.py. */
function Pratinjau({ isi }: { isi: string }) {
  const baris = isi.split('\n')
  const hasil: ReactNode[] = []
  for (let i = 0; i < baris.length; i++) {
    const b = baris[i]
    const gambar = /^!\[(.*)\]\(evidence:(\d+)\)$/.exec(b.trim())
    const grafik = /^!\[.*\]\(grafik:([\d,]+)\)$/.exec(b.trim())
    const judul = /^(#{1,5}) (.*)$/.exec(b)
    if (b.startsWith('|')) {
      const mulai = i
      const tabel: string[][] = []
      for (; i < baris.length && baris[i].startsWith('|'); i++) tabel.push(sel(baris[i]))
      i--
      const [kepala, ...badan] = tabel.filter((r) => !r.every((s) => /^:?-+:?$/.test(s)))
      if (!kepala) continue
      hasil.push(
        <div className="gulir" key={mulai}>
          <table>
            <thead><tr>{kepala.map((s, n) => <th key={n}>{tebal(s)}</th>)}</tr></thead>
            <tbody>{badan.map((r, m) => <tr key={m}>{r.map((s, n) => <td key={n}>{tebal(s)}</td>)}</tr>)}</tbody>
          </table>
        </div>,
      )
    } else if (judul) {
      const H = (['h3', 'h3', 'h4', 'h4', 'h5'] as const)[judul[1].length - 1]
      hasil.push(<H key={i}>{polos(judul[2])}</H>)
    } else if (grafik) hasil.push(<Grafik key={i} jumlah={grafik[1].split(',').map(Number)} />)
    else if (gambar) hasil.push(<img key={i} src={`/api/evidence/${gambar[2]}`} alt={polos(gambar[1])} />)
    else if (b.startsWith('- ')) hasil.push(<p className="butir" key={i}>• {tebal(b.slice(2))}</p>)
    else if (/^\d+\. /.test(b)) hasil.push(<p className="butir" key={i}>{tebal(b)}</p>)
    else if (b.trim()) hasil.push(<p key={i}>{tebal(b)}</p>)
  }
  return <div className="laporan">{hasil}</div>
}

export function BagianLaporan({ proyekId, peran, fokus, onBerubah }: { proyekId: number; peran: Peran; fokus: boolean; onBerubah: () => void }) {
  const bagian = useRef<HTMLElement>(null)
  const [daftar, setDaftar] = useState<Laporan[]>()
  const [galat, setGalat] = useState('')
  const [info, setInfo] = useState('')
  const [sibuk, setSibuk] = useState('')
  const [tanpaAi, setTanpaAi] = useState(false)
  const [dipilih, setDipilih] = useState<Jenis>()
  const [suntingan, setSuntingan] = useState<string | null>(null)
  const [alasan, setAlasan] = useState('')

  const muat = () => api<Laporan[]>(`/proyek/${proyekId}/laporan`).then(setDaftar, (e) => setGalat(pesanGalat(e)))
  useEffect(() => {
    api<Laporan[]>(`/proyek/${proyekId}/laporan`).then(setDaftar, (e) => setGalat(pesanGalat(e)))
  }, [proyekId])

  // Setelah sebuah pretest disetujui, langkah yang wajar berikutnya adalah final.
  const terbaru = daftar?.[0]
  const jenis = dipilih ?? (!terbaru ? 'pretest' : terbaru.status === 'disetujui' ? 'final' : terbaru.jenis)
  const siap = !!daftar
  useEffect(() => { if (fokus && siap) bagian.current?.scrollIntoView() }, [fokus, siap])

  async function jalankan(label: string, aksi: () => Promise<Laporan[]>, sukses = '') {
    setGalat('')
    setInfo('')
    setSibuk(label)
    try {
      setDaftar(await aksi())
      if (sukses) setInfo(sukses)
      onBerubah()
      return true
    } catch (e) {
      setGalat(pesanGalat(e))
      await muat() // tampilkan masalah terbaru, misalnya temuan yang baru saja berubah
      return false
    } finally {
      setSibuk('')
    }
  }

  const generate = () => jalankan(tanpaAi ? 'Menyusun laporan…' : 'AI sedang menyusun laporan. Biasanya kurang dari satu menit…', async () => {
    const r = await api<{ ai_pesan: string | null; temuan_dikembalikan: number | null; laporan: Laporan[] }>(
      `/proyek/${proyekId}/laporan/generate`, 'POST', { jenis, pakai_ai: !tanpaAi })
    setSuntingan(null)
    setInfo(r.temuan_dikembalikan ? `AI mengembalikan temuan #${r.temuan_dikembalikan} ke Red Team, jadi laporan belum dibuat. Alasannya ada di temuan itu.`
      : r.ai_pesan || tanpaAi ? `${r.ai_pesan ?? ''} Draf dibuat tanpa AI. Isi bagian bertanda [Diisi Technical Writer: …].`.trim()
      : 'Draf siap. Periksa bagian yang ditulis AI: ringkasan, rekomendasi, dan kesimpulan.')
    return r.laporan
  })

  const l = daftar?.[0]
  const tw = peran === 'tw'
  const bisaEdit = tw && !!l && (l.status === 'draf' || l.status === 'dikembalikan')
  const ubah = (aksi: string, sukses: string, data?: unknown) => jalankan('Menyimpan…', () => api(`/laporan/${l!.id}/${aksi}`, 'POST', data), sukses)

  return (
    <section className="kartu" ref={bagian}>
      <h2>Laporan</h2>
      {!daftar && !galat && <Memuat teks="Memuat laporan…" />}
      {daftar?.length === 0 && <Kosong judul="Belum ada laporan">{tw ? 'Laporan bisa dibuat begitu Red Team mengirim temuan.' : peran === 'pm' ? 'Laporan disusun Technical Writer setelah Red Team mengirim temuan.' : 'Laporan muncul di sini setelah disetujui PM.'}</Kosong>}
      {tw && daftar && l?.status !== 'diajukan' && (
        <div className="generate">
          <label>Jenis laporan
            <select value={jenis} onChange={(e) => setDipilih(e.target.value as Jenis)}>{JENIS.map(([k, nama]) => <option key={k} value={k}>{nama}</option>)}</select>
          </label>
          <p className="keterangan">{JENIS.find(([k]) => k === jenis)?.[2]}</p>
          <label className="radio"><input type="checkbox" checked={tanpaAi} onChange={(e) => setTanpaAi(e.target.checked)} /> Susun tanpa AI</label>
          <button disabled={!!sibuk || suntingan !== null} onClick={generate}>{l?.jenis === jenis ? 'Buat versi baru' : `Buat draf laporan ${jenis}`}</button>
          {l && l.status !== 'disetujui' && <p>Disusun dari temuan terbaru. Editan di laporan {l.jenis} versi {l.versi} tidak ikut terbawa, dan draf itu tidak bisa dilanjutkan lagi.</p>}
        </div>
      )}
      <div aria-live="polite">
        {galat && (daftar ? <p className="galat" role="alert">{galat}</p> : <GagalMuat pesan={galat} onCoba={() => { setGalat(''); muat() }} />)}
        {sibuk && <Memuat teks={sibuk} />}
        {info && <p className="info">{info}</p>}
      </div>
      {l && (
        <>
          <p className="kepala-laporan">Laporan {l.jenis}, versi {l.versi} <span className={`label ${l.status === 'disetujui' ? 'diterima' : l.status === 'dikembalikan' ? 'perlu_perbaikan' : ''}`}>{STATUS[l.status]}</span></p>
          {l.alasan_kembali && <p className="peringatan">Dikembalikan PM: {l.alasan_kembali}</p>}
          {l.masalah.length > 0 && <div className="peringatan"><strong>Belum bisa {l.status === 'diajukan' ? 'disetujui' : 'diajukan'}</strong><ul>{l.masalah.map((m) => <li key={m}>{m}</li>)}</ul></div>}
          {l.temuan_belum_masuk.length > 0 && <p className="peringatan">Temuan yang belum masuk laporan ini: {l.temuan_belum_masuk.map((i) => `#${i}`).join(', ')}.</p>}
          {l.status === 'disetujui' && <p><a href={`/api/laporan/${l.id}/pdf`} download>Unduh PDF</a></p>}
          {tw && (
            <p>
              <a href={`/api/laporan/${l.id}/docx`} download>Unduh DOCX</a>{' '}
              <span className="keterangan">Untuk dikerjakan di Word. Perubahan di Word tidak kembali ke sini, jadi salin hasil akhirnya lewat Edit laporan sebelum mengajukan ke PM.</span>
            </p>
          )}
          {suntingan !== null && bisaEdit ? (
            <form onSubmit={async (e) => {
              e.preventDefault()
              if (await jalankan('Menyimpan…', () => api(`/laporan/${l.id}`, 'PUT', { isi_markdown: suntingan }), 'Laporan tersimpan.')) setSuntingan(null)
            }}>
              <label>Isi laporan (Markdown)<textarea className="editor" rows={24} required value={suntingan} onChange={(e) => setSuntingan(e.target.value)} /></label>
              <div className="aksi">
                <button type="button" className="sekunder" onClick={() => setSuntingan(null)}>Batal</button>
                <button disabled={!!sibuk}>Simpan laporan</button>
              </div>
            </form>
          ) : <Pratinjau isi={l.isi_markdown} />}
          {bisaEdit && suntingan === null && (
            <div className="aksi">
              <button className="sekunder" onClick={() => setSuntingan(l.isi_markdown)}>Edit laporan</button>
              <button disabled={!!sibuk || l.masalah.length > 0} onClick={() => ubah('ajukan', 'Laporan diajukan ke PM.')}>Ajukan ke PM</button>
            </div>
          )}
          {peran === 'pm' && l.status === 'diajukan' && (
            <>
              <form onSubmit={async (e) => { e.preventDefault(); if (await ubah('kembalikan', 'Laporan dikembalikan ke Technical Writer.', { alasan })) setAlasan('') }}>
                <label>Alasan laporan dikembalikan<textarea rows={2} required minLength={5} maxLength={2000} value={alasan} onChange={(e) => setAlasan(e.target.value)} /></label>
                <button className="sekunder" disabled={!!sibuk}>Kembalikan laporan</button>
              </form>
              <button className="terima" disabled={!!sibuk || l.masalah.length > 0} onClick={() => ubah('setujui', 'Laporan disetujui.')}>Setujui laporan</button>
            </>
          )}
        </>
      )}
      {daftar?.slice(1).some((x) => x.status === 'disetujui') && (
        <>
          <h3>Laporan lain yang disetujui</h3>
          <ul>{daftar.slice(1).filter((x) => x.status === 'disetujui').map((x) => <li key={x.id}><a href={`/api/laporan/${x.id}/pdf`} download>Laporan {x.jenis} versi {x.versi} (PDF)</a></li>)}</ul>
        </>
      )}
    </section>
  )
}
