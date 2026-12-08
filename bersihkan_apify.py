import re
import pandas as pd

INPUT = "komentar_tiktok_berlabel.csv"
OUTPUT = "komentar_tiktok_bersih_apify.xlsx"

def bersihkan_teks(t):
    if pd.isna(t):
        return ""
    t = str(t)
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t)   # karakter kontrol
    t = re.sub(r"\s*[\r\n]+\s*", " ", t)                  # baris baru -> 1 spasi
    t = re.sub(r"[ \t]{2,}", " ", t)                      # spasi ganda
    t = re.sub(r"(.)\1{9,}", r"\1\1\1", t)                # karakter berulang 10x+ -> 3x
    return t.strip()

def kunci_duplikat(t):
    """Teks tanpa awalan '@user:' (komentar yang di-repost/dikutip), huruf kecil."""
    t = re.sub(r"^@[^:]{1,40}:+\s*", "", t)
    return re.sub(r"\W+", " ", t.lower()).strip()

df = pd.read_csv(INPUT, encoding="utf-8-sig")
print("Kolom yang ada:", list(df.columns))

# Samakan nama kolom (format sendiri maupun format Apify)
df = df.rename(columns={
    "waktu": "created_at",
    "createTimeISO": "created_at",
    "komentar": "text",
    "like": "likes",
    "diggCount": "likes",
})

sebelum = len(df)
df["text"] = df["text"].apply(bersihkan_teks)

# 1) buang komentar kosong (termasuk label "Kosong")
df = df[df["text"] != ""]
if "sentimen" in df.columns:
    df = df[df["sentimen"].astype(str).str.strip() != "Kosong"]
n_kosong = sebelum - len(df)

# 2) buang duplikat persis (waktu + teks sama)
df = df.drop_duplicates(subset=["created_at", "text"])

# 3) buang komentar copy-paste/spam: teks sama (>= 30 huruf) walau waktunya beda.
#    Teks pendek seperti "😂" atau "wkwk" tidak disentuh karena wajar sama.
df["_kunci"] = df["text"].apply(kunci_duplikat)
panjang = df["_kunci"].str.len() >= 30
df = pd.concat([df[~panjang], df[panjang].drop_duplicates(subset="_kunci")])
df = df.drop(columns="_kunci")

# rapikan tipe data
df["likes"] = pd.to_numeric(df["likes"], errors="coerce").fillna(0).astype(int)

# is_reply: hanya "true" atau "false"; kosong / tidak dikenal -> "false"
if "is_reply" in df.columns:
    df["is_reply"] = (df["is_reply"].astype(str).str.strip().str.lower()
                     .map({"true": "true", "false": "false", "1": "true", "0": "false"})
                     .fillna("false"))
else:
    df["is_reply"] = "false"

df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce", utc=True)
df["created_at"] = df["created_at"].dt.tz_convert("Asia/Jakarta").dt.tz_localize(None)  # jam WIB, tanpa zona (Excel)

# cegah teks dibaca sebagai rumus Excel (dilakukan terakhir agar tidak mengganggu deduplikasi)
df["text"] = df["text"].apply(lambda t: " " + t if t[:1] in ("=", "+", "-") else t)

# urutan kolom yang rapi
urutan = [k for k in ["created_at", "text", "likes", "is_reply", "sentimen"] if k in df.columns]
df = df[urutan + [k for k in df.columns if k not in urutan]]

df = df.sort_values("likes", ascending=False).reset_index(drop=True)

with pd.ExcelWriter(OUTPUT, engine="openpyxl", datetime_format="yyyy-mm-dd hh:mm:ss") as w:
    df.to_excel(w, index=False, sheet_name="Komentar")
    ws = w.sheets["Komentar"]
    lebar = {"created_at": 20, "text": 80, "likes": 10, "is_reply": 10, "sentimen": 12}
    for i, kol in enumerate(df.columns):
        huruf = ws.cell(row=1, column=i + 1).column_letter
        ws.column_dimensions[huruf].width = lebar.get(kol, 15)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

print(f"Awal: {sebelum} baris | kosong dibuang: {n_kosong} | duplikat dibuang: {sebelum - n_kosong - len(df)}")
print(f"Selesai: {len(df)} baris. Disimpan di {OUTPUT}")
if "sentimen" in df.columns:
    print(df["sentimen"].value_counts())
