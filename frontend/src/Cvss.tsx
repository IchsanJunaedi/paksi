import { useEffect, useState } from 'react'
import { api, type Severity } from './api'
import { LabelSeverity } from './komponen'
import { pesanGalat } from './umum'

type Metrik = [kode: string, nama: string, pilihan: [string, string][]]
const DAMPAK: [string, string][] = [['H', 'High'], ['L', 'Low'], ['N', 'None']]
/** Metrik dasar CVSS 4.0, urut sesuai penulisan vektor. */
const GRUP: [string, Metrik[]][] = [
  ['Cara menyerang', [
    ['AV', 'Attack Vector', [['N', 'Network'], ['A', 'Adjacent'], ['L', 'Local'], ['P', 'Physical']]],
    ['AC', 'Attack Complexity', [['L', 'Low'], ['H', 'High']]],
    ['AT', 'Attack Requirements', [['N', 'None'], ['P', 'Present']]],
    ['PR', 'Privileges Required', [['N', 'None'], ['L', 'Low'], ['H', 'High']]],
    ['UI', 'User Interaction', [['N', 'None'], ['P', 'Passive'], ['A', 'Active']]],
  ]],
  ['Dampak ke sistem yang diuji', [['VC', 'Confidentiality', DAMPAK], ['VI', 'Integrity', DAMPAK], ['VA', 'Availability', DAMPAK]]],
  ['Dampak ke sistem lain', [['SC', 'Confidentiality', DAMPAK], ['SI', 'Integrity', DAMPAK], ['SA', 'Availability', DAMPAK]]],
]
const KODE = GRUP.flatMap(([, m]) => m.map(([k]) => k))

/** Vektor baru dilaporkan setelah kesebelas metrik dipilih; skor dihitung server. */
export function PilihCvss({ awal, onUbah }: { awal: string | null; onUbah: (vektor: string | null) => void }) {
  const [nilai, setNilai] = useState<Record<string, string>>(() => Object.fromEntries((awal ?? '').split('/').slice(1).map((b) => b.split(':'))))
  const [hasil, setHasil] = useState<{ vektor: string; skor?: number; severity?: Severity; galat?: string }>()
  const kurang = KODE.filter((k) => !nilai[k]).length
  const vektor = kurang ? null : `CVSS:4.0/${KODE.map((k) => `${k}:${nilai[k]}`).join('/')}`

  useEffect(() => {
    if (!vektor) return
    let aktif = true
    api<{ skor: number; severity: Severity }>('/cvss', 'POST', { vektor }).then(
      (h) => { if (aktif) setHasil({ vektor, ...h }) }, (e) => { if (aktif) setHasil({ vektor, galat: pesanGalat(e) }) })
    return () => { aktif = false }
  }, [vektor])

  function pilih(kode: string, v: string) {
    const baru = { ...nilai, [kode]: v }
    setNilai(baru)
    onUbah(KODE.every((k) => baru[k]) ? `CVSS:4.0/${KODE.map((k) => `${k}:${baru[k]}`).join('/')}` : null)
  }
  const kini = hasil?.vektor === vektor ? hasil : undefined

  return (
    <div className="cvss">
      {GRUP.map(([judul, metrik]) => (
        <div key={judul}>
          <h4>{judul}</h4>
          {metrik.map(([kode, nama, pilihan]) => (
            <fieldset className="metrik" key={kode}>
              <legend>{nama} <span className="keterangan">{kode}</span></legend>
              <div>
                {pilihan.map(([v, label]) => (
                  <label key={v}><input type="radio" name={`cvss-${kode}`} checked={nilai[kode] === v} onChange={() => pilih(kode, v)} /><span>{label}</span></label>
                ))}
              </div>
            </fieldset>
          ))}
        </div>
      ))}
      <div className="skor" aria-live="polite">
        {!vektor ? <span>Pilih {kurang} metrik lagi untuk melihat skor.</span>
          : kini?.galat ? <span>{kini.galat}</span>
          : kini?.severity ? <><strong>{kini.skor?.toFixed(1)}</strong><LabelSeverity nilai={kini.severity} /><code>{vektor}</code></>
          : <span>Menghitung skor…</span>}
      </div>
    </div>
  )
}
