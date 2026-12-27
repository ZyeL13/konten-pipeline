# Character Animation Foundation — Asset Gap Analysis
27 Dec 2026. Aset: sprite-pack chibi 24 pose + avatar-pack bust 10 pose.

## Yang sudah ada
- Chibi full-body: berdiri, jalan, lari, samping, belakang, belakang-samping,
  silang, nunjuk-kamera (kaki kepotong di sheet), jempol, cek-jam, garuk-kepala,
  duduk-bosan, duduk-capek, duduk-silang, santai, marah, nunduk-saku, berdiri-saku.
- Ekspresi wajah chibi: netral, marah, kaget, senyum/smug, capek, tunduk.
- Bust presenter: hook, skeptis, mikir, kaget, jempol, nunjuk, tegas, laptop, capek, hp.

## Yang kurang (urut prioritas)
1. Blink bust hook: ADA (hook-blink.png), kepala agak nunduk, swap terasa loncat sedikit.
2. Mouth set bust hook: ADA (closed/half/wide/o), wide kebablasan jadi kaget, pakai hemat di RMS tinggi.
3. Walk cycle chibi 6-8 frame (sekarang cuma 1 pose jalan + 1 lari, cycle pakai flip+bounce).
4. Layer pisah: kepala/badan/lengan untuk gesture independen (sekarang sprite utuh).
5. Ekspresi confused/sarcastic/happy bust (sekarang skeptis/mikir menutup sebagian).
6. Pose nunjuk-kamera utuh (kaki kepotong).
7. Rambut/pakaian layer untuk secondary motion.

## Pendekatan
Sprite-based untuk pose/ekspresi yang ada + procedural motion (breathing, weight
shift, bounce, head tilt, squash halus) di engine. Layer-based nanti kalau blink
dan mouth set sudah digenerate. Jangan campur chibi dan bust dalam satu scene.
