"""Vídeo nuevo 7 · «Pruébala gratis 7 días» (AutoPrevias 7, Demo → Basic/Plus). 4K vertical a 120 fps, con voz (Ximena).
Capturas reales de la Demo: `python marketing/videos/kit/capture_demo.py` (→ docs/manual/_work/demo)."""
SPEC = dict(
    tall=True, lang="es", fps=120, res="4k",
    voice="edge:es-ES-XimenaNeural", speed=1.2, groove_from=2.4,
    scenes=[
        # 1 · Gancho
        dict(type="words", dur=2.8, bars=True, top=500, gap=0.4,
             vo="¿Una previa profesional de tu tema? Gratis.",
             lines=[dict(t="TU PREVIA", size=200), dict(t="PROFESIONAL", size=160),
                    dict(t="GRATIS", cls="red", size=320, big=True)]),
        # 2 · Giro
        dict(type="words", dur=2.6, bars=True, top=560, gap=0.45,
             vo="Prueba Autoprevias Demo, siete días.",
             lines=[dict(t="AUTOPREVIAS", size=170), dict(t="DEMO", cls="red", size=300, big=True), dict(t="7 DÍAS", size=190)]),
        # 3 · Arrastras el tema y lo escucha entero
        dict(type="shot", edition="demo", dur=5.0, steps=3, logo=3.9,
             caps=[dict(at=0.15, until=2.2, num="01", title="Arrastra <em>tu tema</em>", sub="MP3, WAV, FLAC, AIFF o M4A", step=0),
                   dict(at=2.3, until=4.9, num="02", title="Lo escucha <em>entero</em>", sub="Con su porcentaje real", step=0)],
             imgs=[dict(at=0, name="01_bienvenida"), dict(at=2.2, name="02_analisis")],
             cam=[dict(at=0, d=0, c="welcome.drop", z=1.6), dict(at=2.2, d=0.7, c=[1120, 560], z=1.55)],
             cur=[dict(at=0.05, set=[600, 1100]), dict(at=0.3, d=0.9, to="welcome.open_btn"), dict(at=2.3, d=0.6, to=[1750, 1180])],
             clicks=[dict(at=1.6, to="welcome.open_btn")],
             hls=[dict(at=1.55, hold=0.6, box="welcome.open_btn", pad=6)],
             vo="Arrastras tu tema, y Autoprevias lo escucha entero.", vo_at=0.2),
        # 4 · Elige los mejores momentos
        dict(type="shot", edition="demo", dur=3.6, steps=3, logo=2.8,
             caps=[dict(at=0.15, until=3.5, num="03", title="Los <em>mejores momentos</em>", sub="AutoPrevias elige los cortes", step=1)],
             imgs=[dict(at=0, name="03_cargada")],
             cam=[dict(at=0, d=0, c="loaded.waveform", z=1.75)],
             cur=[dict(at=0.05, set=[1700, 1300]), dict(at=0.4, d=1.0, to=[1450, 980])],
             hls=[dict(at=0.5, hold=2.8, box="loaded.waveform", pad=4)],
             vo="Elige solo los mejores momentos.", vo_at=0.2),
        # 5 · Plantillas de duración
        dict(type="shot", edition="demo", dur=4.8, steps=3, logo=3.8,
             caps=[dict(at=0.15, until=4.7, num="04", title="Elige <em>cuánto dura</em>", sub="15 s · 30 s · 1 min · 2 min", step=1)],
             imgs=[dict(at=0, name="03_cargada"), dict(at=1.55, name="03_p30"), dict(at=3.05, name="03_p120")],
             cam=[dict(at=0, d=0, c=[680, 1330], z=1.6)],
             cur=[dict(at=0.05, set=[600, 1400]), dict(at=0.6, d=0.8, to=[1240, 1275]), dict(at=2.1, d=0.8, to=[1240, 1400])],
             clicks=[dict(at=1.5, to=[1240, 1275]), dict(at=3.0, to=[1240, 1400])],
             hls=[dict(at=1.45, hold=0.7, box="loaded.p30", pad=4), dict(at=2.95, hold=1.2, box="loaded.p120", pad=4)],
             vo="Y tú eliges cuánto dura: quince, treinta segundos, uno o dos minutos.", vo_at=0.2),
        # 6 · Un clic y lista
        dict(type="shot", edition="demo", dur=4.8, steps=3, logo=3.8,
             caps=[dict(at=0.15, until=2.4, num="05", title="Un clic: <em>generar</em>", sub="En MP3, listo para redes", step=2),
                   dict(at=2.5, until=4.7, num="✓", title="Tu previa, <em>lista</em>", sub="Escúchala al momento", step=2)],
             imgs=[dict(at=0, name="03b_exportar"), dict(at=2.4, name="08_generada")],
             cam=[dict(at=0, d=0, c=[650, 560], z=1.9), dict(at=1.1, d=0.7, c="export.generate", z=1.9), dict(at=2.45, d=0.7, c="generated.waveform", z=1.45)],
             cur=[dict(at=0.05, set=[500, 700]), dict(at=1.1, d=0.9, to="export.generate"), dict(at=2.7, d=0.8, to="generated.player")],
             clicks=[dict(at=2.2, to="export.generate")],
             hls=[dict(at=2.15, hold=0.5, box="export.generate", pad=6), dict(at=2.6, hold=1.9, box="generated.success", pad=4)],
             confetti=2.5, vo="Un clic… y tu previa, lista.", vo_at=0.3),
        # 7 · Gratis
        dict(type="words", dur=3.0, bars=True, top=520, gap=0.45,
             vo="Siete días gratis, con tus propios temas.",
             lines=[dict(t="7 DÍAS", size=240), dict(t="GRATIS", cls="red", size=300, big=True), dict(t="CON TUS TEMAS", size=130)]),
        # 8 · ¿Te convence? Basic o Plus
        dict(type="compare", dur=5.6, vo_at=0.3,
             vos=[dict(t="¿Te convence? Pásate a Basic,", at=0.3), dict(t="o a Plus, con todo: cortes, efectos y vídeo.")],
             panels=[dict(name="BASIC", cls="basic big", top=260, at=0.2, items_at=["v1+0.3", "v1+0.7", "v1+1.1"],
                          items=["Cortes y efectos a mano", "MP3 320 kbps", "Vídeo para redes"]),
                     dict(name="PLUS", cls="plus big", top=1000, at="v2", items_at=["v2+0.3", "v2+0.8", "v2+1.3"],
                          items=["Todo lo de Basic", "WAV 24 bit y FLAC", "Vídeo sin marca de agua"])]),
        # 9 · Cierre de siempre
        dict(type="cta", dur=5.4, click_at=3.6, line1="Tu previa en 30 segundos.", line2="", buy_lbl="PRUÉBALA EN",
             vo="Tu previa en treinta segundos. Pruébala en Peijip.", vo_at=0.8),
    ])
