import { useRef, type ReactNode } from 'react'
import type { Proyek, Severity } from './api'
import { NAMA_SEVERITY, NAMA_STATUS } from './umum'

export function Memuat({ teks = 'Memuat…' }: { teks?: string }) {
  return <p className="memuat" role="status"><span className="putar" aria-hidden="true" />{teks}</p>
}

export function GagalMuat({ pesan, onCoba }: { pesan: string; onCoba: () => void }) {
  return (
    <div className="galat" role="alert">
      <p>{pesan}</p>
      <button type="button" className="sekunder" onClick={onCoba}>Coba lagi</button>
    </div>
  )
}

export function Kosong({ judul, children }: { judul: string; children?: ReactNode }) {
  return <div className="kosong"><strong>{judul}</strong>{children && <p>{children}</p>}</div>
}

/** Input file dengan teks Indonesia; tulisan bawaan browser mengikuti bahasa sistem. */
export function PilihFile({ label, accept, file, disabled, onPilih }: {
  label: string; accept: string; file?: File; disabled?: boolean; onPilih: (f: File) => void
}) {
  const ref = useRef<HTMLInputElement>(null)
  return (
    <div className="pilih-file">
      <input ref={ref} type="file" accept={accept} aria-label={label} hidden onChange={(e) => {
        const f = e.target.files?.[0]
        e.target.value = ''
        if (f) onPilih(f)
      }} />
      <button type="button" className="sekunder" disabled={disabled} onClick={() => ref.current?.click()}>{label}</button>
      {file && <span>{file.name}</span>}
    </div>
  )
}

export function Logo() {
  return (
    <svg className="logo" viewBox="4 4 25 24" aria-hidden="true">
      <path d="M5 18 14 15 21 5 22 15 28 14 20 21 9 27 13 20Z" fill="currentColor" />
      <path d="M14 15 21 5 22 15 13 20Z" fill="#f08a4b" />
    </svg>
  )
}

const IKON = {
  proyek: 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z',
  antrean: 'M4 13h4l2 3h4l2-3h4M4 13l3-8h10l3 8v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z',
  audit: 'M12 7v5l3 2M4 12a8 8 0 1 0 2.5-5.8M4 4v4h4',
  keluar: 'M10 5H5v14h5M14 8l4 4-4 4M18 12H9',
  cari: 'M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM16 16l4 4',
}
export function Ikon({ nama }: { nama: keyof typeof IKON }) {
  return <svg className="ikon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={IKON[nama]} /></svg>
}

/** Inisial proyek. Warnanya tetap untuk proyek yang sama. */
export function Lambang({ id, nama }: { id: number; nama: string }) {
  return <span className={`lambang w${id % 5}`} aria-hidden="true">{nama.split(/\s+/).slice(0, 2).map((k) => k[0]).join('').toUpperCase()}</span>
}

export const StatusProyek = ({ status }: { status: Proyek['status'] }) => <span className={`status ${status}`}>{NAMA_STATUS[status]}</span>

export const LabelSeverity = ({ nilai }: { nilai: Severity | null }) => <span className={`label sev-${nilai ?? 'kosong'}`}>{nilai ? NAMA_SEVERITY[nilai] : 'Severity kosong'}</span>
