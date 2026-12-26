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
export type DetailProyek = Proyek & {
  anggota: Anggota[]
  scope_berlaku: Scope | null
  ada_scope_menunggu: boolean
  // Hanya dikirim ke PM:
  scope_menunggu?: Scope | null
  calon_anggota?: Anggota[]
}

export class GalatApi extends Error {
  status: number
  constructor(status: number, pesan: string) {
    super(pesan)
    this.status = status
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
    throw new GalatApi(0, 'Server tidak bisa dihubungi.')
  }
  if (!r.ok) {
    const isi = await r.json().catch(() => null)
    const detail = isi?.detail
    const pesan = Array.isArray(detail)
      ? detail.map((d: { msg: string }) => d.msg.replace('Value error, ', '')).join(' ')
      : detail
    throw new GalatApi(r.status, typeof pesan === 'string' && pesan ? pesan : `Terjadi kesalahan (${r.status}).`)
  }
  return r.status === 204 ? (undefined as T) : r.json()
}
