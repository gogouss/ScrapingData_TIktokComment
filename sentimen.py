"""
Menambahkan kolom sentimen ke komentar_tiktok.csv
Install dulu:
    pip install transformers torch pandas
"""
import re
import pandas as pd
from transformers import pipeline

INPUT = "komentar_tiktok.csv"
OUTPUT = "komentar_tiktok_sentimen.csv"
MODEL = "w11wo/indonesian-roberta-base-sentiment-classifier"  # label: positive / neutral / negative
BATCH = 32

# Kata kasar/umpatan: jika muncul, langsung dianggap negatif (model kadang meleset di bahasa gaul)
KATA_KASAR = {
    "anjing", "anjg", "anj", "bangsat", "bgst", "babi", "goblok", "goblog", "gblk",
    "tolol", "bego", "bodoh", "kontol", "kntl", "tai", "taik", "brengsek", "bajingan",
    "keparat", "sampah", "idiot", "kampret", "asu", "jancok", "jancuk", "memek",
}

# Normalisasi singkatan umum supaya model lebih paham
SLANG = {
    "gk": "tidak", "ga": "tidak", "gak": "tidak", "nggak": "tidak", "ngga": "tidak",
    "tdk": "tidak", "yg": "yang", "dgn": "dengan", "krn": "karena", "jgn": "jangan",
    "udh": "sudah", "udah": "sudah", "blm": "belum", "bgt": "banget", "aja": "saja",
    "sm": "sama", "kalo": "kalau", "klo": "kalau", "org": "orang", "trs": "terus",
}

def bersihkan(teks: str) -> str:
    teks = str(teks or "").lower()
    teks = re.sub(r"@\w+", " ", teks)            # hapus mention
    teks = re.sub(r"http\S+", " ", teks)         # hapus link
    teks = re.sub(r"(.)\1{2,}", r"\1\1", teks)   # "bangeeet" -> "bangeet"
    kata = [SLANG.get(k, k) for k in teks.split()]
    return " ".join(kata).strip()

def ada_kata_kasar(teks: str) -> bool:
    kata = set(re.findall(r"[a-z]+", teks))
    return bool(kata & KATA_KASAR)

def main():
    df = pd.read_csv(INPUT)
    df["text"] = df["text"].fillna("")
    bersih = df["text"].map(bersihkan)

    clf = pipeline("sentiment-analysis", model=MODEL, tokenizer=MODEL)

    label, skor = [], []
    idx_isi = [i for i, t in enumerate(bersih) if t]   # hanya teks yang tidak kosong
    hasil = clf([bersih[i] for i in idx_isi], batch_size=BATCH,
                truncation=True, max_length=128)
    peta = dict(zip(idx_isi, hasil))

    for i, t in enumerate(bersih):
        if not t:                       # komentar kosong / hanya emoji / sticker
            label.append("neutral"); skor.append(None)
        elif ada_kata_kasar(t):
            label.append("negative"); skor.append(1.0)
        else:
            label.append(peta[i]["label"]); skor.append(round(peta[i]["score"], 4))

    df["sentimen"] = label
    df["skor"] = skor
    df["negatif"] = df["sentimen"].map(lambda s: "Ya" if s == "negative" else "Bukan")

    df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Tersimpan {len(df)} baris di {OUTPUT}")
    print(df["negatif"].value_counts())

if __name__ == "__main__":
    main()
