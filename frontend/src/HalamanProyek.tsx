import { useEffect, useState } from 'react'
import { api, kirimScope, type DetailProyek, type IsiScope, type ItemScope, type Method, type Pengguna, type Scope } from './api'
import { EditorItem } from './ItemScope'
import { KotakScope } from './KotakScope'
import { BagianLaporan } from './Laporan'
import { DaftarTemuan } from './Temuan'
import { GagalMuat, Kosong, Lambang, Memuat, StatusProyek } from './komponen'
import { NAMA_METHOD, NAMA_PERAN, pesanGalat, tanggal } from './umum'

type Jalankan = (aksi: () => Promise<DetailProyek>, sukses?: string) => Promise<boolean>
type Asal = 'proyek' | 'scope'

function DaftarItem({ judul, items }: { judul: string; items: ItemScope[] }) {
  return (
    <div>
      <h3>{judul}</h3>
      {items.length === 0 ? <p>Tidak ada.</p> : (
        <ul>{items.map((i, n) => <li key={n}>{i.nilai} <small>({i.tipe})</small></li>)}</ul>
      )}
    </div>
  )
}

function IsiScopeTampil({ scope }: { scope: Scope }) {
  return (
    <>
      <p>
        Periode pengujian: {scope.periode_mulai || scope.periode_selesai
          ? `${tanggal(scope.periode_mulai)} sampai ${tanggal(scope.periode_selesai)}` : 'tidak tertulis di scope'}
      </p>
      <div className="dua">
        <DaftarItem judul="Boleh diuji" items={scope.items.filter((i) => i.jenis === 'in_scope')} />
        <DaftarItem judul="Dilarang" items={scope.items.filter((i) => i.jenis === 'dilarang')} />
      </div>
    </>
  )
}

function EditorScope({ scope, tombol, sibuk, onSimpan, onUbah }: {
  scope: Scope; tombol: string; sibuk: boolean; onSimpan: (isi: IsiScope) => void; onUbah?: () => void
}) {
  const [isi, setIsi] = useState<IsiScope>({
    method: scope.method, periode_mulai: scope.periode_mulai, periode_selesai: scope.periode_selesai,
    deadline: scope.deadline, items: scope.items,
  })
  const ubah = (baru: Partial<IsiScope>) => { setIsi({ ...isi, ...baru }); onUbah?.() }

  return (
    <form onSubmit={(e) => { e.preventDefault(); onSimpan(isi) }}>
      <div className="dua">
        <label>
          Metode
          <select value={isi.method ?? ''} onChange={(e) => ubah({ method: (e.target.value || null) as Method | null })}>
            <option value="">Kosong</option>
            {Object.entries(NAMA_METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </label>
        <label>Deadline laporan<input type="date" value={isi.deadline ?? ''} onChange={(e) => ubah({ deadline: e.target.value || null })} /></label>
        <label>Periode mulai<input type="date" value={isi.periode_mulai ?? ''} onChange={(e) => ubah({ periode_mulai: e.target.value || null })} /></label>
        <label>Periode selesai<input type="date" value={isi.periode_selesai ?? ''} onChange={(e) => ubah({ periode_selesai: e.target.value || null })} /></label>
      </div>
      <EditorItem items={isi.items} onUbah={(items) => ubah({ items })} />
      <div className="aksi">
        <button disabled={sibuk}>{tombol}</button>
      </div>
    </form>
  )
}

function Persetujuan({ proyek, scope, sibuk, belumDisimpan, onSetujui }: {
  proyek: DetailProyek; scope: Scope; sibuk: boolean; belumDisimpan: boolean
  onSetujui: (pilihan: { method_dari?: Asal; deadline_dari?: Asal }) => void
}) {
  const [methodDari, setMethodDari] = useState<Asal>()
  const [deadlineDari, setDeadlineDari] = useState<Asal>()
  const bedaMethod = scope.method !== null && scope.method !== proyek.method
  const bedaDeadline = scope.deadline !== null && scope.deadline !== proyek.deadline

  const pilihan = (nama: string, dariProyek: string, dariScope: string, nilai: Asal | undefined, atur: (a: Asal) => void) => (
    <fieldset>
      <legend>{nama} berbeda. Mana yang dipakai?</legend>
      <label className="radio"><input type="radio" name={nama} checked={nilai === 'proyek'} onChange={() => atur('proyek')} /> Isian proyek: {dariProyek}</label>
      <label className="radio"><input type="radio" name={nama} checked={nilai === 'scope'} onChange={() => atur('scope')} /> Isi scope: {dariScope}</label>
    </fieldset>
  )

  return (
    <div className="setujui">
      {bedaMethod && pilihan('Metode', NAMA_METHOD[proyek.method], NAMA_METHOD[scope.method!], methodDari, setMethodDari)}
      {bedaDeadline && pilihan('Deadline', tanggal(proyek.deadline), tanggal(scope.deadline), deadlineDari, setDeadlineDari)}
      {belumDisimpan && <p>Simpan perubahan dulu sebelum menyetujui.</p>}
      <button
        disabled={sibuk || belumDisimpan || (bedaMethod && !methodDari) || (bedaDeadline && !deadlineDari)}
        onClick={() => onSetujui({ method_dari: methodDari, deadline_dari: deadlineDari })}
      >
        Setujui scope versi {scope.nomor_versi}
      </button>
    </div>
  )
}

function ScopeMenunggu({ proyek, scope, sibuk, jalankan }: { proyek: DetailProyek; scope: Scope; sibuk: boolean; jalankan: Jalankan }) {
  const [belumDisimpan, setBelumDisimpan] = useState(false)
  return (
    <section className="kartu">
      <h2>Scope versi {scope.nomor_versi}, menunggu persetujuan</h2>
      {scope.items.length === 0 ? <p className="peringatan">AI belum berhasil memilah teks ini. Isi target dan larangan secara manual di bawah, atau tulis ulang scope.</p>
        : <p>Periksa apakah AI sudah memilah dengan benar, lalu setujui supaya Red Team bisa mulai.</p>}
      {!!scope.info_kurang?.length && (
        <div className="peringatan">
          <strong>Informasi yang kurang</strong>
          <ul>{scope.info_kurang.map((k, n) => <li key={n}>{k.pertanyaan}{k.bidang === 'method' && ` Kalau kosong, dipakai isian proyek: ${NAMA_METHOD[proyek.method]}.`}{k.bidang === 'deadline' && ` Kalau kosong, dipakai isian proyek: ${tanggal(proyek.deadline)}.`}</li>)}</ul>
        </div>
      )}
      <EditorScope
        scope={scope} tombol="Simpan perubahan" sibuk={sibuk} onUbah={() => setBelumDisimpan(true)}
        onSimpan={async (isi) => {
          if (await jalankan(() => api(`/scope/${scope.id}`, 'PUT', isi), 'Perubahan scope tersimpan.')) setBelumDisimpan(false)
        }}
      />
      <details><summary>Lihat teks asli</summary><pre>{scope.file_asli}</pre></details>
      <Persetujuan
        proyek={proyek} scope={scope} sibuk={sibuk} belumDisimpan={belumDisimpan}
        onSetujui={(p) => jalankan(() => api(`/scope/${scope.id}/setujui`, 'POST', p), 'Scope disetujui.')}
      />
    </section>
  )
}

function Tim({ proyek, sibuk, jalankan }: { proyek: DetailProyek; sibuk: boolean; jalankan: Jalankan }) {
  const [dipilih, setDipilih] = useState(() => new Set(proyek.anggota.map((a) => a.id)))
  const calon = proyek.calon_anggota
  if (!calon) {
    return (
      <section className="kartu tim">
        <h2>Tim</h2>
        {proyek.anggota.length === 0 && <p>Belum ada anggota tim.</p>}
        <ul>{proyek.anggota.map((a) => <li key={a.id}>{a.nama} ({NAMA_PERAN[a.peran]})</li>)}</ul>
      </section>
    )
  }
  return (
    <section className="kartu tim">
      <h2>Tim</h2>
      {calon.map((a) => (
        <label className="radio" key={a.id}>
          <input type="checkbox" checked={dipilih.has(a.id)} onChange={(e) => {
            const baru = new Set(dipilih)
            if (e.target.checked) baru.add(a.id)
            else baru.delete(a.id)
            setDipilih(baru)
          }} /> {a.nama} ({NAMA_PERAN[a.peran]})
        </label>
      ))}
      <button disabled={sibuk} onClick={() => jalankan(() => api(`/proyek/${proyek.id}/anggota`, 'POST', { pengguna_ids: [...dipilih] }), 'Tim tersimpan.')}>Simpan tim</button>
    </section>
  )
}

function UbahProyek({ proyek, sibuk, onSimpan, onBatal }: {
  proyek: DetailProyek; sibuk: boolean; onSimpan: (isi: Pick<DetailProyek, 'nama' | 'method' | 'deadline'>) => void; onBatal: () => void
}) {
  const [isi, setIsi] = useState({ nama: proyek.nama, method: proyek.method, deadline: proyek.deadline })
  return (
    <form onSubmit={(e) => { e.preventDefault(); onSimpan(isi) }}>
      <label>Nama proyek<input required maxLength={200} value={isi.nama} onChange={(e) => setIsi({ ...isi, nama: e.target.value })} /></label>
      <label>Metode
        <select value={isi.method} onChange={(e) => setIsi({ ...isi, method: e.target.value as Method })}>
          {Object.entries(NAMA_METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
      </label>
      <label>Deadline<input type="date" required value={isi.deadline} onChange={(e) => setIsi({ ...isi, deadline: e.target.value })} /></label>
      <p className="keterangan">Kalau metode diganti, draf laporan harus dibuat ulang. Laporan yang sudah disetujui tidak berubah.</p>
      <div className="aksi">
        <button type="button" className="sekunder" onClick={onBatal}>Batal</button>
        <button disabled={sibuk}>Simpan</button>
      </div>
    </form>
  )
}

/** fokus: 'laporan' atau 'temuan/<id>', dari tautan antrean. */
export function HalamanProyek({ id, pengguna, fokus }: { id: number; pengguna: Pengguna; fokus: string }) {
  const peran = pengguna.peran
  const [membuatTemuan, setMembuatTemuan] = useState(false)
  const pm = peran === 'pm'
  const [proyek, setProyek] = useState<DetailProyek>()
  const [galat, setGalat] = useState('')
  const [info, setInfo] = useState('')
  const [sibuk, setSibuk] = useState(false)
  const [membaca, setMembaca] = useState(false)
  const [teksScope, setTeksScope] = useState('')
  const [mengubah, setMengubah] = useState(false)
  const [ubahData, setUbahData] = useState(false)
  // Laporan memengaruhi status proyek dan temuan; temuan memengaruhi laporan.
  const [laporanBerubah, setLaporanBerubah] = useState(0)
  const [temuanBerubah, setTemuanBerubah] = useState(0)

  useEffect(() => {
    api<DetailProyek>(`/proyek/${id}`).then(setProyek, (e) => setGalat(pesanGalat(e)))
  }, [id, laporanBerubah])

  const jalankan: Jalankan = async (aksi, sukses = '') => {
    setGalat('')
    setInfo('')
    setSibuk(true)
    try {
      setProyek(await aksi())
      setInfo(sukses)
      return true
    } catch (e) {
      setGalat(pesanGalat(e))
      return false
    } finally {
      setSibuk(false)
    }
  }

  async function bacaScope() {
    let pesanAi: string | null = null
    setMembaca(true)
    const ok = await jalankan(async () => {
      const r = await kirimScope(id, teksScope)
      pesanAi = r.ai_pesan
      return r.proyek
    })
    setMembaca(false)
    if (!ok) return
    setTeksScope('')
    setInfo(pesanAi ? `${pesanAi} Teks tersimpan; isi scope secara manual di bawah.` : 'Scope sudah dipilah AI. Periksa hasilnya sebelum menyetujui.')
  }

  const pesan = (
    <div aria-live="polite">
      {galat && <p className="galat" role="alert">{galat}</p>}
      {info && <p className="info">{info}</p>}
    </div>
  )
  if (!proyek) {
    return galat ? (
      <>
        <GagalMuat pesan={galat} onCoba={() => { setGalat(''); setLaporanBerubah((n) => n + 1) }} />
        <p><a href="#">Kembali ke semua proyek</a></p>
      </>
    ) : <Memuat teks="Memuat proyek…" />
  }
  const { scope_berlaku: berlaku, scope_menunggu: menunggu } = proyek

  return (
    <>
      <p className="kembali"><a href="#">{pm ? 'Semua proyek' : peran === 'redteam' ? 'Proyek saya' : 'Antrean kerja'}</a></p>
      <div className="judul-proyek besar">
        <Lambang id={proyek.id} nama={proyek.nama} />
        <div><h1>{proyek.nama}</h1><StatusProyek status={proyek.status} /></div>
      </div>
      <div className="dua-kolom">
      <aside className="kartu fakta">
      {ubahData ? (
        <UbahProyek proyek={proyek} sibuk={sibuk} onBatal={() => setUbahData(false)} onSimpan={async (isi) => {
          if (await jalankan(() => api(`/proyek/${id}`, 'PUT', isi), 'Data proyek tersimpan.')) { setUbahData(false); setTemuanBerubah((n) => n + 1) }
        }} />
      ) : <>
      <dl className="ringkas">
        <div><dt>Perusahaan</dt><dd>{proyek.klien}</dd></div>
        <div><dt>Metode</dt><dd>{NAMA_METHOD[proyek.method]}</dd></div>
        <div><dt>Deadline</dt><dd>{tanggal(proyek.deadline)}</dd></div>
      </dl>
      {pm && <button className="sekunder" onClick={() => setUbahData(true)}>Ubah data proyek</button>}
      </>}
      {peran === 'redteam' && berlaku && !membuatTemuan && <button className="utama" onClick={() => setMembuatTemuan(true)}>Kirim temuan</button>}
      </aside>
      <div className="utama-proyek">
      {pesan}
      {!pm && proyek.ada_scope_menunggu && (
        <p className="peringatan">
          {berlaku ? `Ada scope baru yang menunggu persetujuan PM. Sampai disetujui, tetap pakai versi ${berlaku.nomor_versi} di bawah.`
            : 'Scope proyek ini masih menunggu persetujuan PM.'}
        </p>
      )}
      {pm && (
        <section className="kartu">
          <details key={String(!berlaku && !menunggu)} open={!berlaku && !menunggu}>
            <summary>{berlaku || menunggu ? 'Tulis ulang scope' : 'Isi scope'}</summary>
            <form onSubmit={(e) => { e.preventDefault(); bacaScope() }}>
              <KotakScope teks={teksScope} wajib disabled={sibuk} onUbah={setTeksScope} />
              {membaca && <Memuat teks="AI sedang memilah scope. Biasanya kurang dari satu menit…" />}
              <button disabled={sibuk}>Pilah dengan AI</button>
            </form>
          </details>
        </section>
      )}
      {pm && menunggu && <ScopeMenunggu key={menunggu.id} proyek={proyek} scope={menunggu} sibuk={sibuk} jalankan={jalankan} />}
      {berlaku ? (
        <section className="kartu">
          <h2>Scope berlaku (versi {berlaku.nomor_versi})</h2>
          {mengubah && !menunggu ? (
            <EditorScope
              scope={berlaku} tombol="Simpan sebagai versi baru" sibuk={sibuk}
              onSimpan={async (isi) => {
                if (await jalankan(() => api(`/scope/${berlaku.id}`, 'PUT', isi), 'Versi baru dibuat dan menunggu persetujuan.')) setMengubah(false)
              }}
            />
          ) : <IsiScopeTampil scope={berlaku} />}
          {pm && !menunggu && <button className="sekunder" onClick={() => setMengubah(!mengubah)}>{mengubah ? 'Batal' : 'Ubah scope'}</button>}
        </section>
      ) : !menunggu && !proyek.ada_scope_menunggu && <Kosong judul="Belum ada scope">{pm ? 'Tulis deskripsi scope di atas. AI memilahnya, lalu Anda memeriksa dan menyetujuinya.' : 'PM belum mengisi scope proyek ini.'}</Kosong>}
      {berlaku && <DaftarTemuan key={berlaku.id} proyekId={id} pengguna={pengguna} scope={berlaku} fokusId={Number(/^temuan\/(\d+)$/.exec(fokus)?.[1]) || null}
        membuat={membuatTemuan} setMembuat={setMembuatTemuan} segarkan={laporanBerubah} onBerubah={() => setTemuanBerubah((n) => n + 1)} />}
      {berlaku && <BagianLaporan key={`${berlaku.id}-${temuanBerubah}`} proyekId={id} peran={peran} fokus={fokus === 'laporan' && temuanBerubah === 0} onBerubah={() => setLaporanBerubah((n) => n + 1)} />}
      </div>
      <Tim proyek={proyek} sibuk={sibuk} jalankan={jalankan} />
      </div>
    </>
  )
}
