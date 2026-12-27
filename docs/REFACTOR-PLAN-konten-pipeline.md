# Refactor Plan — ZyeL13/konten-pipeline
27 Dec 2026. Status: plan, belum dieksekusi.

## Kondisi repo sekarang
- Pipeline lama "OpenClaw": news_scanner, intent_bot, workers
  (script/visual/voice/edit/qc/upload), main.py. Total ~1.020 baris Python.
- Dashboard Next.js + cache .npm ikut ter-commit, repo 140MB.
- Stack lama: Groq, Pollinations, Edge-TTS. Arah konten sudah berubah total
  ke Bukti Dulu + character animation, fondasi lama tidak relevan.

## Tujuan
Repo yang sama menjadi: (1) character animation engine reusable,
(2) pipeline konten di atas engine. Video adalah konsumen engine.

## Struktur target
```
konten-pipeline/
  engine/
    character.json        # atlas, anchor, layer, clip, transisi
    evaluate.py           # evaluator deterministik murni
    render.py             # blitter Python/Pillow -> FFmpeg
    playground.html       # blitter Canvas2D, input sama
    tests/                # golden frame parity JS vs Python
  assets/
    sprite-pack/          # chibi 24 pose transparan
    avatar-pack/          # bust 10 pose + mouth set + blink
  pipeline/
    script.py             # naskah per episode (config JSON)
    voice.py              # TTS + phonetic override
    cues.py               # cue sheet: state/ekspresi per beat
    episode.py            # render episode dari config + cues
    qc.py                 # frame per beat + transkrip balik
  episodes/
    ep01-receipt-agent.json
  docs/
    RESEARCH-ENGINE.md
    GAP-ANALYSIS.md
    AVATAR-PACK-PROMPTS.md
  README.md
```

## Fase
0. Arsip: branch `legacy` dari HEAD sekarang (4adaba8). Hapus dashboard,
   cache .npm, news scanner, intent bot, workers lama dari main.
1. Atlas + manifest: character.json, anchor kaki, registrasi mouth/blink,
   tes keselarasan kepala antar pose bust.
2. Evaluator v1: evaluate(t, inputs, seed) -> draw list; renderer Python
   dan Canvas; golden-frame test parity.
3. Layer/state: base|gesture|face|mouth|blink, transisi, cue playback.
4. Talking track: amplitude RMS + hysteresis -> closed/half/wide/O,
   blink timer; WebAudio untuk playground live.
5. Fake locomotion: walk/run/turn dari pose yang ada.
6. Pipeline episode: Ep01 di-render ulang dari engine sebagai bukti
   konsumen pertama; QC checklist v4 tetap berlaku.
7. Hanya jika aset layer/sequence digenerate: bone evaluator pass,
   evaluasi ulang IceBones editor.

## Aturan yang dipertahankan
- Tidak campur chibi dan bust dalam satu scene.
- Tidak ada overlay mulut manual; mouth set hasil generate saja.
- Subtitle 1:1, bukti asli di layar, tidak ada janji income.
- Posting manual oleh zyel, tidak ada auto-upload.
- Aset lisensi tidak jelas (sketsa-kartun) tidak masuk repo.

## Risiko
- Parity JS/Python meleset: mitigasi golden-frame test sejak fase 2.
- Aset biner besar di git: PNG transparan ~2MB/pose; pertimbangkan
  git-lfs atau kompres WebP lossless sebelum commit aset.
- Scope creep ke template video sebelum engine lolos visual review:
  fase 6 tidak mulai sebelum fase 1-5 diterima.

## Revisi 27 Dec 2026 (approve dengan revisi)
- Fase 0: branch legacy + tag commit lama; tidak ada penghapusan sebelum
  arsip terverifikasi bisa dipulihkan.
- Talking track: phoneme/viseme mapping + timing dari audio timestamp;
  amplitude RMS hanya fallback, bukan jalur utama (hindari mulut ikan).
- State terpisah per sumbu: body / expression / mouth / blink / gesture.
  Dilarang state kombinasi seperti idle_sarcastic_talking_pointing.
- Kontrak determinisme evaluator: tidak baca system clock, random hanya
  dengan seed, input+timestamp identik = draw list identik, interpolasi
  terdefinisi, frame rate tidak memengaruhi hasil.
- Asset validation sebelum render: anchor, bounding box, transparansi,
  ukuran sprite, registrasi kepala, konsistensi skala, fallback per layer.
- Fase 2.5 Animation Playground sebelum layer/state.
- Acceptance criteria: idle natural 10 detik; blink tidak monoton;
  talking tidak mekanis; ganti ekspresi wajah tidak bergeser; transisi
  pose tanpa teleportasi; frame Canvas/Python konsisten; playback ulang
  identik; satu episode jalan tanpa mengubah engine.
- Prinsip: engine independen dari format video, narasi, identitas konten.
