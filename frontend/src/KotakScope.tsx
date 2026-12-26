import { useState } from 'react'
import { PilihFile } from './komponen'

const CONTOH = `Root: https://api.contoh.test
Endpoint: /v1/login, /v1/pesanan, /v1/profil
Web: https://shop.contoh.test

Dilarang: /v1/bayar, serangan DoS
Periode: 5 sampai 16 Januari 2027`

export function KotakScope({ teks, wajib = false, disabled, onUbah }: {
  teks: string; wajib?: boolean; disabled: boolean; onUbah: (teks: string) => void
}) {
  const [galat, setGalat] = useState('')

  async function ambil(file: File) {
    setGalat('')
    if (file.size > 100_000) return setGalat('File scope maksimal 100 KB.')
    try {
      onUbah(new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer()))
    } catch {
      setGalat('File scope harus teks UTF-8.')
    }
  }

  return (
    <div className="kotak-scope">
      <label>Deskripsi scope
        <textarea rows={9} required={wajib} disabled={disabled} maxLength={100000} placeholder={CONTOH} value={teks} onChange={(e) => onUbah(e.target.value)} />
      </label>
      <p className="keterangan">Tulis bebas: root, semua endpoint, yang dilarang, dan periode. AI memilahnya, lalu Anda periksa sebelum berlaku.</p>
      <PilihFile label="Ambil dari file .md" accept=".md" disabled={disabled} onPilih={ambil} />
      {galat && <p className="galat" role="alert">{galat}</p>}
    </div>
  )
}
