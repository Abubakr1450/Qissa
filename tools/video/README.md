# Видео серий 3–5 «Письма в полночь»

Картинка и звук собираются кодом (Python, OpenCV, NumPy, SciPy, ffmpeg). Голоса пока нет: в местах реплик музыка приглушена, чтобы позже наложить озвучку RU и UZ.

Сборка серии N (3, 4 или 5) из этой папки:

    python3 render.py epN full outN
    python3 audio.py epN epN.wav
    ffmpeg -f concat -safe 0 -i outN/list.txt -i epN.wav -map 0:v -map 1:a -c:v copy \
      -af loudnorm=I=-20:TP=-1.5 -c:a aac -b:a 96k -ac 1 -movflags +faststart letter-N.mp4

Когда будет голос: смешать дорожку голоса с epN.wav, собрать отдельные letter-N-ru.mp4 и letter-N-uz.mp4 и указать их в catalog.json в полях video и audio.ru / audio.uz.
