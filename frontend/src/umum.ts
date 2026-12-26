import type { Method, Peran, Proyek, Severity } from './api'

export const NAMA_PERAN: Record<Peran, string> = { pm: 'PM', redteam: 'Red Team', tw: 'Technical Writer' }
export const NAMA_METHOD: Record<Method, string> = { black_box: 'Black box', grey_box: 'Grey box', white_box: 'White box' }
export const NAMA_STATUS: Record<Proyek['status'], string> = {
  draft: 'Belum ada scope',
  menunggu_scope: 'Menunggu scope',
  berjalan: 'Berjalan',
  review_laporan: 'Laporan diperiksa PM',
  selesai: 'Selesai',
}

export const NAMA_SEVERITY: Record<Severity, string> = { critical: 'Critical', high: 'High', medium: 'Medium', low: 'Low', info: 'Info' }

export const pesanGalat = (e: unknown) => (e instanceof Error ? e.message : 'Terjadi kesalahan.')

export const tanggal = (iso: string | null, bulan: 'long' | 'short' = 'long') =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('id-ID', { day: 'numeric', month: bulan, year: 'numeric' }) : 'Kosong'
