import type { ItemScope } from './api'

const TIPE: [ItemScope['tipe'], string, string][] = [
  ['url', 'URL / root endpoint', 'https://api.contoh.test/v1'],
  ['domain', 'Domain', '*.contoh.test'],
  ['ip', 'IP', '203.0.113.10'],
  ['cidr', 'Rentang IP', '203.0.113.0/24'],
  ['aplikasi', 'Aplikasi', 'Nama aplikasi'],
  ['aktivitas', 'Aktivitas', 'Serangan denial of service'],
]
const BAGIAN: [ItemScope['jenis'], string, string][] = [
  ['in_scope', 'Boleh diuji', 'Semua path di bawah URL ini ikut boleh diuji. Subdomain hanya ikut kalau ditulis *.domain.'],
  ['dilarang', 'Dilarang', 'Selalu menang atas daftar yang boleh diuji.'],
]

/** Daftar target yang boleh diuji dan yang dilarang. */
export function EditorItem({ items, onUbah }: { items: ItemScope[]; onUbah: (items: ItemScope[]) => void }) {
  const ubah = (n: number, baru: Partial<ItemScope>) => onUbah(items.map((i, m) => (m === n ? { ...i, ...baru } : i)))
  return BAGIAN.map(([jenis, judul, ket]) => (
    <fieldset className="grup-scope" key={jenis}>
      <legend>{judul}</legend>
      <p className="keterangan">{ket}</p>
      {items.map((item, n) => item.jenis === jenis && (
        <div className="baris-item" key={n}>
          <select aria-label={`Tipe ${judul} ${n + 1}`} value={item.tipe} onChange={(e) => ubah(n, { tipe: e.target.value as ItemScope['tipe'] })}>
            {TIPE.filter(([t]) => t !== 'aktivitas' || jenis === 'dilarang' || item.tipe === t).map(([t, nama]) => <option key={t} value={t}>{nama}</option>)}
          </select>
          <input aria-label={`Isi ${judul} ${n + 1}`} required placeholder={TIPE.find(([t]) => t === item.tipe)?.[2]} value={item.nilai} onChange={(e) => ubah(n, { nilai: e.target.value })} />
          <button type="button" className="sekunder" aria-label={`Hapus ${judul} ${n + 1}`} onClick={() => onUbah(items.filter((_, m) => m !== n))}>Hapus</button>
        </div>
      ))}
      <button type="button" className="sekunder" onClick={() => onUbah([...items, { jenis, tipe: 'url', nilai: '' }])}>{jenis === 'in_scope' ? 'Tambah target' : 'Tambah larangan'}</button>
    </fieldset>
  ))
}
