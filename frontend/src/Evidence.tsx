import { useRef, useState } from 'react'
import type { Evidence } from './api'

const gambar = (nama: string) => /\.(png|jpe?g)$/i.test(nama)

/** Gambar tampil langsung dan bisa diperbesar; PDF dan TXT diunduh. */
export function DaftarEvidence({ daftar, disabled = false, onHapus }: {
  daftar: Evidence[]; disabled?: boolean; onHapus?: (e: Evidence) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [besar, setBesar] = useState<Evidence>()

  return (
    <>
      <ul className="evidence">
        {daftar.map((e) => (
          <li key={e.id}>
            {gambar(e.nama_file) ? (
              <button type="button" className="perbesar" aria-label={`Perbesar ${e.nama_file}`} onClick={() => { setBesar(e); dialog.current?.showModal() }}>
                <img src={`/api/evidence/${e.id}`} alt={e.keterangan || e.nama_file} loading="lazy" />
              </button>
            ) : <div className="bukan-gambar">{e.nama_file.split('.').pop()?.toUpperCase()}</div>}
            <span>{e.keterangan || e.nama_file}</span>
            <span className="aksi-evidence">
              <a href={`/api/evidence/${e.id}`} download aria-label={`Unduh ${e.nama_file}`}>Unduh</a>
              {onHapus && (
                <button type="button" className="tautan" disabled={disabled} aria-label={`Hapus ${e.nama_file}`}
                  onClick={() => { if (confirm(`Hapus ${e.nama_file}? File ini tidak bisa dikembalikan.`)) onHapus(e) }}>Hapus</button>
              )}
            </span>
          </li>
        ))}
      </ul>
      <dialog ref={dialog} className="lihat-gambar" onClick={(e) => { if (e.target === dialog.current) dialog.current?.close() }} onClose={() => setBesar(undefined)}>
        {besar && <img src={`/api/evidence/${besar.id}`} alt={besar.keterangan || besar.nama_file} />}
        <div><span>{besar?.keterangan || besar?.nama_file}</span><button type="button" className="sekunder" onClick={() => dialog.current?.close()}>Tutup</button></div>
      </dialog>
    </>
  )
}
