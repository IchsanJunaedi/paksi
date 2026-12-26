"""Perulangan agen: model memilih tool, kode menjalankan dan mencatatnya."""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from openai import OpenAI
from pydantic import ValidationError

from app.config import wajib
from app.db import catat_audit
from app.kuota import pakai_satu

MAKS_LANGKAH = 8
BATAS_WAKTU = 90  # detik untuk satu tugas


class GalatTool(Exception):
    """Kesalahan yang dikembalikan ke model supaya bisa diperbaiki."""


@dataclass
class Tool:
    nama: str
    deskripsi: str
    parameter: dict
    jalankan: Callable[[dict], str]

    def skema(self) -> dict:
        return {
            "type": "function",
            "function": {"name": self.nama, "description": self.deskripsi, "parameters": self.parameter},
        }


def klien_llm() -> OpenAI:
    return OpenAI(base_url=wajib("LLM_BASE_URL"), api_key=wajib("LLM_API_KEY"), timeout=30, max_retries=1)


def _jalankan_tool(tools: dict[str, Tool], nama: str, argumen: str) -> tuple[bool, str]:
    if nama not in tools:
        return False, f"Tool {nama} tidak tersedia."
    try:
        data = json.loads(argumen or "{}")
        if not isinstance(data, dict):
            raise GalatTool("Argumen harus berupa objek JSON.")
        return True, tools[nama].jalankan(data)
    except json.JSONDecodeError:
        return False, "Argumen bukan JSON yang sah."
    except ValidationError as e:
        return False, "; ".join(f"{'.'.join(map(str, g['loc']))}: {g['msg']}" for g in e.errors())
    except GalatTool as e:
        return False, str(e)


def jalankan_agen(
    conn: psycopg.Connection,
    sistem: str,
    pesan: str,
    daftar_tool: list[Tool],
    objek: str,
    sudah_selesai: Callable[[], bool] = lambda: False,
) -> None:
    """Berhenti saat sudah_selesai, saat model tidak memanggil tool lagi, atau setelah MAKS_LANGKAH pemanggilan."""
    tools = {t.nama: t for t in daftar_tool}
    klien, model = klien_llm(), wajib("LLM_MODEL")
    riwayat: list[dict] = [{"role": "system", "content": sistem}, {"role": "user", "content": pesan}]
    langkah, mulai = 0, time.monotonic()
    while langkah < MAKS_LANGKAH:
        if time.monotonic() - mulai > BATAS_WAKTU:
            raise RuntimeError("Agen melewati batas waktu.")
        pakai_satu(conn)
        jawaban = klien.chat.completions.create(
            model=model, messages=riwayat, tools=[t.skema() for t in daftar_tool], temperature=0
        )
        if not jawaban.choices:
            raise RuntimeError("Model mengirim jawaban kosong.")
        balasan = jawaban.choices[0].message
        if not balasan.tool_calls:
            return
        riwayat.append(balasan.model_dump(exclude_none=True))
        for panggilan in balasan.tool_calls:
            if langkah >= MAKS_LANGKAH:
                return
            langkah += 1
            nama, argumen = panggilan.function.name, panggilan.function.arguments
            berhasil, hasil = _jalankan_tool(tools, nama, argumen)
            catat_audit(
                conn, "ai", f"tool:{nama}", objek, {"argumen": argumen, "berhasil": berhasil, "hasil": hasil}
            )
            conn.commit()
            if sudah_selesai():
                return
            riwayat.append({"role": "tool", "tool_call_id": panggilan.id, "content": hasil})
