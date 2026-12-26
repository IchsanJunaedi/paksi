export type Peran = 'pm' | 'redteam' | 'tw'
export type Pengguna = { id: number; nama: string; email: string; peran: Peran }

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
      headers: data === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: data === undefined ? undefined : JSON.stringify(data),
    })
  } catch {
    throw new GalatApi(0, 'Server tidak bisa dihubungi.')
  }
  if (!r.ok) {
    const isi = await r.json().catch(() => null)
    throw new GalatApi(r.status, typeof isi?.detail === 'string' ? isi.detail : `Terjadi kesalahan (${r.status}).`)
  }
  return r.status === 204 ? (undefined as T) : r.json()
}
