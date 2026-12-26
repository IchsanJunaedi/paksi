import { useEffect, useState, type FormEvent } from 'react'
import { api, GalatApi, type Pengguna } from './api'
import { DaftarProyek } from './DaftarProyek'
import { HalamanProyek } from './HalamanProyek'
import { NAMA_PERAN, pesanGalat } from './umum'

const proyekDariHash = () => Number(/^#proyek\/(\d+)$/.exec(location.hash)?.[1]) || null

function Login({ onMasuk }: { onMasuk: (p: Pengguna) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [galat, setGalat] = useState('')
  const [memuat, setMemuat] = useState(false)

  async function kirim(e: FormEvent) {
    e.preventDefault()
    setGalat('')
    setMemuat(true)
    try {
      onMasuk(await api<Pengguna>('/login', 'POST', { email, password }))
    } catch (err) {
      setGalat(pesanGalat(err))
      setMemuat(false)
    }
  }

  return (
    <main className="login">
      <h1>PAKSI</h1>
      <p>Ruang kerja konsultan pentest</p>
      <form onSubmit={kirim}>
        <label>
          Email
          <input type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          Password
          <input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {galat && <p className="galat" role="alert">{galat}</p>}
        <button disabled={memuat}>{memuat ? 'Memeriksa…' : 'Masuk'}</button>
      </form>
    </main>
  )
}

export default function App() {
  // undefined = sesi belum diperiksa, null = belum login
  const [pengguna, setPengguna] = useState<Pengguna | null>()
  const [galat, setGalat] = useState('')
  const [proyekId, setProyekId] = useState(proyekDariHash)

  useEffect(() => {
    const ganti = () => setProyekId(proyekDariHash())
    addEventListener('hashchange', ganti)
    return () => removeEventListener('hashchange', ganti)
  }, [])

  useEffect(() => {
    api<Pengguna>('/saya').then(setPengguna, (e) => {
      if (!(e instanceof GalatApi && e.status === 401)) setGalat(pesanGalat(e))
      setPengguna(null)
    })
  }, [])

  async function keluar() {
    try {
      await api('/logout', 'POST')
      setGalat('')
      location.hash = ''
      setPengguna(null)
    } catch (e) {
      setGalat(pesanGalat(e))
    }
  }

  if (pengguna === undefined) return <p className="memuat">Memuat…</p>

  return (
    <>
      {galat && <p className="galat" role="alert">{galat}</p>}
      {pengguna === null ? (
        <Login onMasuk={(p) => { setGalat(''); setPengguna(p) }} />
      ) : (
        <>
          <header>
            <a href="#"><strong>PAKSI</strong></a>
            <span>{pengguna.nama} ({NAMA_PERAN[pengguna.peran]})</span>
            <button onClick={keluar}>Keluar</button>
          </header>
          <main>
            {proyekId ? <HalamanProyek key={proyekId} id={proyekId} pm={pengguna.peran === 'pm'} /> : <DaftarProyek pm={pengguna.peran === 'pm'} />}
          </main>
        </>
      )}
    </>
  )
}
