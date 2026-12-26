import { useRef, type ReactNode } from 'react'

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
