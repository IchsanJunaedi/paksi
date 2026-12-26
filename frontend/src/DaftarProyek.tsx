import { useEffect, useState, type FormEvent } from 'react'
import { api, type Klien, type Method, type Proyek } from './api'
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
          Method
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

export function DaftarProyek({ pm }: { pm: boolean }) {
  const [proyek, setProyek] = useState<Proyek[]>()
  const [galat, setGalat] = useState('')

  useEffect(() => {
    api<Proyek[]>('/proyek').then(setProyek, (e) => setGalat(pesanGalat(e)))
  }, [])

  return (
    <>
      <h1>Proyek</h1>
      {galat && <p className="galat" role="alert">{galat}</p>}
      {!proyek && !galat && <p>Memuat…</p>}
      {proyek?.length === 0 && <p>{pm ? 'Belum ada proyek.' : 'Belum ada proyek yang ditugaskan kepada Anda.'}</p>}
      {!!proyek?.length && (
        <div className="gulir">
          <table>
            <thead><tr><th>Proyek</th><th>Klien</th><th>Method</th><th>Deadline</th><th>Status</th></tr></thead>
            <tbody>
              {proyek.map((p) => (
                <tr key={p.id}>
                  <td><a href={`#proyek/${p.id}`}>{p.nama}</a></td>
                  <td>{p.klien}</td>
                  <td>{NAMA_METHOD[p.method]}</td>
                  <td>{tanggal(p.deadline)}</td>
                  <td>{NAMA_STATUS[p.status]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {pm && <FormProyek />}
    </>
  )
}
