import { useEffect, useState, type FormEvent } from 'react'
import { api, GalatApi, type Peran, type Pengguna } from './api'
import { HalamanAudit } from './Audit'
import { DaftarProyek } from './DaftarProyek'
import { HalamanProyek } from './HalamanProyek'
import { Ikon, Logo, Memuat } from './komponen'
import { NAMA_PERAN, pesanGalat } from './umum'

const bacaHash = () => location.hash.replace(/^#/, '')
const proyekDariHash = (hash: string) => Number(/^proyek\/(\d+)(?:\/|$)/.exec(hash)?.[1]) || null

function Login({ info, onMasuk }: { info: string; onMasuk: (p: Pengguna) => void }) {
  const [demo, setDemo] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [galat, setGalat] = useState('')
  const [memuat, setMemuat] = useState(false)

  useEffect(() => {
    api<{ aktif: boolean }>('/demo').then((d) => setDemo(d.aktif), () => {})
  }, [])

  async function masuk(aksi: () => Promise<Pengguna>) {
    setGalat('')
    setMemuat(true)
    try {
      onMasuk(await aksi())
    } catch (err) {
      setGalat(pesanGalat(err))
      setMemuat(false)
    }
  }

  const kirim = (e: FormEvent) => {
    e.preventDefault()
    masuk(() => api('/login', 'POST', { email, password }))
  }

  return (
    <div className="login">
      <div className="sampul">
        <Logo />
        <h1>PAKSI</h1>
        <p>Ruang kerja konsultan pentest, dari scope sampai laporan.</p>
      </div>
      <main>
      <h2>Masuk</h2>
      {info && <p className="info">{info}</p>}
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
      {demo && (
        <section className="demo">
          <h2>Coba akun demo</h2>
          <p className="keterangan">Masuk tanpa password. Semua data di sini karangan.</p>
          {(Object.keys(NAMA_PERAN) as Peran[]).map((p) => (
            <button key={p} className="sekunder" disabled={memuat} onClick={() => masuk(() => api('/login-demo', 'POST', { peran: p }))}>Masuk sebagai {NAMA_PERAN[p]}</button>
          ))}
        </section>
      )}
      </main>
    </div>
  )
}

export default function App() {
  // undefined = sesi belum diperiksa, null = belum login
  const [pengguna, setPengguna] = useState<Pengguna | null>()
  const [galat, setGalat] = useState('')
  const [info, setInfo] = useState('')
  const [hash, setHash] = useState(bacaHash)
  const proyekId = proyekDariHash(hash)

  useEffect(() => {
    const ganti = () => { setHash(bacaHash()); scrollTo(0, 0) }
    const habis = () => { setInfo('Sesi Anda sudah berakhir. Silakan masuk lagi.'); setPengguna(null) }
    addEventListener('hashchange', ganti)
    addEventListener('sesi-habis', habis)
    return () => { removeEventListener('hashchange', ganti); removeEventListener('sesi-habis', habis) }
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

  if (pengguna === undefined) return <main><Memuat /></main>

  return (
    <>
      {galat && <p className="galat" role="alert">{galat}</p>}
      {pengguna === null ? (
        <Login info={info} onMasuk={(p) => { setGalat(''); setInfo(''); setPengguna(p) }} />
      ) : (
        <div className="kerangka">
          <header>
            <a className="merek" href="#"><Logo />PAKSI</a>
            <nav>
              <a href="#" aria-current={hash !== 'audit' ? 'page' : undefined}><Ikon nama={pengguna.peran === 'tw' ? 'antrean' : 'proyek'} />{pengguna.peran === 'tw' ? 'Antrean' : 'Proyek'}</a>
              {pengguna.peran === 'pm' && <a href="#audit" aria-current={hash === 'audit' ? 'page' : undefined}><Ikon nama="audit" />Jejak audit</a>}
            </nav>
            <p className="akun"><strong>{pengguna.nama}</strong><span>{NAMA_PERAN[pengguna.peran]}</span></p>
            <button className="keluar" onClick={keluar}><Ikon nama="keluar" />Keluar</button>
          </header>
          <main>
            {hash === 'audit' && pengguna.peran === 'pm' ? <HalamanAudit /> : proyekId ? <HalamanProyek key={hash} id={proyekId} pengguna={pengguna} fokus={hash.split('/').slice(2).join('/')} /> : <DaftarProyek peran={pengguna.peran} />}
          </main>
        </div>
      )}
    </>
  )
}
