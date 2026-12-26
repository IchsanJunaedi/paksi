import { useEffect, useState } from 'react'
import { api, type RingkasProyek, type Temuan } from './api'
import { GagalMuat, Kosong, LabelSeverity, Memuat } from './komponen'
import { pesanGalat } from './umum'

/** Temuan yang menunggu pemeriksaan TW, urut dari proyek dengan deadline terdekat. */
export function AntreanTemuan({ proyek }: { proyek: RingkasProyek[] }) {
  const [isi, setIsi] = useState<{ p: RingkasProyek; t: Temuan }[]>()
  const [galat, setGalat] = useState('')
  const [ulang, setUlang] = useState(0)

  useEffect(() => {
    Promise.all(proyek.filter((p) => p.temuan_dikirim > 0).map(async (p) =>
      (await api<Temuan[]>(`/proyek/${p.id}/temuan`)).filter((t) => t.terkirim && !t.di_luar_scope && t.status !== 'diterima').map((t) => ({ p, t })),
    )).then((d) => setIsi(d.flat()), (e) => setGalat(pesanGalat(e)))
  }, [proyek, ulang])

  return (
    <section className="kartu">
      <h2>Antrean temuan</h2>
      {galat && <GagalMuat pesan={galat} onCoba={() => { setGalat(''); setUlang((n) => n + 1) }} />}
      {!isi && !galat && <Memuat teks="Memuat antrean…" />}
      {isi?.length === 0 && <Kosong judul="Tidak ada temuan yang menunggu" />}
      {!!isi?.length && (
        <ul className="antrean">
          {isi.map(({ p, t }) => (
            <li key={t.id}>
              <a href={`#proyek/${p.id}/temuan/${t.id}`}>
                <strong>{t.judul}</strong>
                <span className="label-baris"><LabelSeverity nilai={t.severity} />{t.status === 'perlu_perbaikan' && <span className="label ai">AI minta dilengkapi</span>}</span>
                <span className="keterangan">#{t.id} · {p.nama} · {t.evidence.length} evidence · dari {t.pembuat}</span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
