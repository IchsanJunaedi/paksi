export type Peran = 'pm' | 'redteam' | 'tw'
export type Pengguna = { id: number; nama: string; email: string; peran: Peran }

export type Method = 'black_box' | 'grey_box' | 'white_box'
export type Klien = { id: number; nama: string }
export type Anggota = { id: number; nama: string; peran: Peran }
export type ItemScope = {
  jenis: 'in_scope' | 'dilarang'
  tipe: 'domain' | 'url' | 'ip' | 'cidr' | 'aplikasi' | 'aktivitas'
  nilai: string
}
export type IsiScope = {
  method: Method | null
  periode_mulai: string | null
  periode_selesai: string | null
  deadline: string | null
  items: ItemScope[]
}
export type Scope = IsiScope & {
  id: number
  nomor_versi: number
  // Hanya dikirim ke PM:
  file_asli?: string
  info_kurang?: { bidang: string; pertanyaan: string }[]
}
export type Proyek = {
  id: number
  nama: string
  klien: string
  method: Method
  deadline: string
  status: 'draft' | 'menunggu_scope' | 'berjalan' | 'review_laporan' | 'selesai'
}
export type RingkasProyek = Proyek & {
  sisa_hari: number
  temuan_total: number
  temuan_diterima: number
  temuan_dikirim: number
  temuan_perlu_perbaikan: number
  scope_menunggu: boolean
  temuan_saya: number
  /** Temuan terkirim yang belum ada di laporan terbaru. */
  temuan_belum_dilaporkan: number
  status_laporan: Laporan['status'] | null
  temuan_diuji_ulang: number
  temuan_closed: number
  retest_belum_dilaporkan: number
  /** Jumlah target in-scope per tipe, dari scope yang sudah disetujui. */
  aset: Partial<Record<ItemScope['tipe'], number>>
}
export type BarisAudit = {
  id: number
  waktu: string
  aktor: 'ai' | 'manusia'
  nama: string | null
  peran: Peran | null
  aksi: string
  objek: string
  detail: Record<string, unknown>
  proyek_id: number | null
  proyek: string | null
}
export type HalamanAudit = { baris: BarisAudit[]; ada_lagi: boolean; ai_hari_ini: { terpakai: number; batas: number } }
export type DetailProyek = Proyek & {
  anggota: Anggota[]
  scope_berlaku: Scope | null
  ada_scope_menunggu: boolean
  // Hanya dikirim ke PM:
  scope_menunggu?: Scope | null
  calon_anggota?: Anggota[]
}

export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'
export type PenolakanScope = { pesan: string; aturan: ItemScope[]; scope_versi: number | null }
export type IsiTemuan = {
  judul: string
  target: string
  deskripsi: string
  langkah: string
  dampak: string
  saran: string
  /** Kalau diisi, server menghitung severity dari sini. */
  cvss_vektor: string | null
  severity: Severity | null
}
export type Evidence = { id: number; nama_file: string; keterangan: string }
export type HasilRetest = 'diperbaiki' | 'sebagian' | 'belum'
export type Retest = { id: number; hasil: HasilRetest; catatan: string; penguji: string; dibuat_pada: string; evidence: Evidence[] }
export type Temuan = IsiTemuan & {
  id: number
  cvss_skor: number | null
  status: 'draft' | 'dikirim' | 'perlu_perbaikan' | 'diterima'
  di_luar_scope: boolean
  penolakan_scope: PenolakanScope | null
  pembuat: string
  dibuat_oleh: number
  /** Isi saat ini sudah dikirim Red Team, jadi boleh dipakai TW di draf walau belum diterima. */
  terkirim: boolean
  evidence: Evidence[]
  komentar: { id: number; penulis: string; peran: Peran | null; jenis: 'alasan' | 'balasan'; isi: string; dibuat_pada: string }[]
  /** Terbaru dulu. */
  retest: Retest[]
}

export type Laporan = {
  id: number
  jenis: 'pretest' | 'retest' | 'final'
  versi: number
  status: 'draf' | 'diajukan' | 'dikembalikan' | 'disetujui'
  isi_markdown: string
  alasan_kembali: string | null
  masalah: string[]
  temuan_belum_masuk: number[]
}

export class GalatApi extends Error {
  status: number
  penolakan?: PenolakanScope
  constructor(status: number, pesan: string, penolakan?: PenolakanScope) {
    super(pesan)
    this.status = status
    this.penolakan = penolakan
  }
}

export async function api<T>(jalur: string, metode = 'GET', data?: unknown): Promise<T> {
  let r: Response
  try {
    r = await fetch(`/api${jalur}`, {
      method: metode,
      headers: data === undefined || data instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
      body: data === undefined || data instanceof FormData ? data : JSON.stringify(data),
    })
  } catch {
    throw new GalatApi(0, 'Server tidak bisa dihubungi. Periksa koneksi internet, lalu coba lagi.')
  }
  if (!r.ok) {
    if (r.status >= 500) throw new GalatApi(r.status, 'Server sedang bermasalah. Coba lagi sebentar.')
    if (r.status === 401 && !['/login', '/saya'].includes(jalur)) dispatchEvent(new Event('sesi-habis'))
    const isi = await r.json().catch(() => null)
    const detail = isi?.detail
    if (typeof detail?.pesan === 'string') throw new GalatApi(r.status, detail.pesan, detail)
    const pesan = detail
    throw new GalatApi(r.status, typeof pesan === 'string' && pesan ? pesan : `Terjadi kesalahan (${r.status}).`)
  }
  return r.status === 204 ? (undefined as T) : r.json()
}

/** Teks disimpan sebagai versi scope baru, lalu dipilah AI. Hasilnya menunggu persetujuan PM. */
export function kirimScope(proyekId: number, teks: string) {
  const data = new FormData()
  data.append('file', new File([teks], 'scope.md', { type: 'text/markdown' }))
  return api<{ ai_pesan: string | null; proyek: DetailProyek }>(`/proyek/${proyekId}/scope`, 'POST', data)
}
