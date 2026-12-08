import re
import pandas as pd

INPUT = "komentar_tiktok_sentimen.csv"
OUTPUT = "komentar_tiktok_bersih.xlsx"

def bersihkan_teks(t):
    if pd.isna(t):
        return ""
    t = str(t)
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t)   # karakter kontrol
    t = re.sub(r"\s*[\r\n]+\s*", " ", t)                  # semua baris baru -> 1 spasi
    t = re.sub(r"[ \t]{2,}", " ", t)                      # spasi ganda
    t = re.sub(r"(.)\1{9,}", r"\1\1\1", t)                # karakter/emoji berulang 10x+ -> 3x
    t = t.strip()
    if t[:1] in ("=", "+", "-", "@"):                     # cegah dibaca sebagai rumus
        t = " " + t
    return t

# dtype str agar cid tidak rusak
df = pd.read_csv(INPUT, dtype={"cid": str, "username": str}, encoding="utf-8-sig")

df["text"] = df["text"].apply(bersihkan_teks)
df["username"] = df["username"].fillna("").str.strip()

# buang komentar kosong dan duplikat
sebelum = len(df)
df = df[df["text"] != ""]
df = df.drop_duplicates(subset="cid")

# rapikan tipe data
df["likes"] = pd.to_numeric(df["likes"], errors="coerce").fillna(0).astype(int)
df["replies"] = pd.to_numeric(df["replies"], errors="coerce").fillna(0).astype(int)
df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")

# urutkan dari like terbanyak
df = df.sort_values("likes", ascending=False).reset_index(drop=True)

# simpan ke Excel (cid tetap teks)
with pd.ExcelWriter(OUTPUT, engine="openpyxl", datetime_format="yyyy-mm-dd hh:mm:ss") as w:
    df.to_excel(w, index=False, sheet_name="Komentar")
    ws = w.sheets["Komentar"]
    for row in ws.iter_rows(min_row=2, min_col=1, max_col=1):
        row[0].number_format = "@"
    for kolom, lebar in zip("ABCDEF", [22, 22, 80, 10, 10, 20]):
        ws.column_dimensions[kolom].width = lebar
    ws.freeze_panes = "A2"

print(f"Selesai: {sebelum} -> {len(df)} baris. Disimpan di {OUTPUT}")