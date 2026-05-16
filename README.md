# OpenGradient Memory Assistant

Aplikasi tingkat menengah yang menggabungkan **LLM terverifikasi OpenGradient** (TEE + x402) dengan **MemSync** untuk memori jangka panjang.

Berdasarkan dokumentasi: https://docs.opengradient.ai/

## Fitur

- Chat web dengan pemilihan model TEE (GPT, Claude, Gemini)
- Mode settlement x402: `PRIVATE`, `BATCH_HASHED`, `INDIVIDUAL_FULL`
- Integrasi MemSync: simpan percakapan, semantic search, profil pengguna
- Mode demo tanpa kunci API (berjalan langsung)
- Link ke [OpenGradient Explorer](https://explorer.opengradient.ai/) saat inferensi live

## Menjalankan

```bash
cd opengradient-assistant
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python run.py
```

Buka http://127.0.0.1:8000

## Konfigurasi (opsional)

| Variabel | Deskripsi |
|----------|-----------|
| `OG_PRIVATE_KEY` | Wallet Ethereum untuk LLM ($OPG di Base) |
| `MEMSYNC_API_KEY` | API key MemSync |
| `DEMO_MODE` | `false` untuk memaksa mode live jika kunci ada |

## Arsitektur

```
Browser → FastAPI (/api/chat)
           ├─ MemSync API (memori & profil)
           └─ opengradient.LLM (TEE + x402)
```

## Referensi

- [Python SDK](https://docs.opengradient.ai/developers/sdk/)
- [LLM Inference](https://docs.opengradient.ai/developers/sdk/llm)
- [MemSync](https://docs.opengradient.ai/developers/memsync/)
