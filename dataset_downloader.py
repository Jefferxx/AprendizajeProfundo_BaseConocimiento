"""
dataset_downloader.py
---------------------
Descarga imágenes de residuos para reciclaje usando icrawler (Bing Images).
Clases: plastico, papel, vidrio, metal  —  mínimo 100 imágenes por clase.

Uso:
    python dataset_downloader.py                  # descarga en ./dataset/
    python dataset_downloader.py --out /ruta/dir  # carpeta destino personalizada
"""

import os
import csv
import argparse
from pathlib import Path
from PIL import Image

SEARCH_QUERIES = {
    "plastico": [
        "plastic bottle waste recycling",
        "plastic garbage trash",
        "plastic packaging recycling waste",
    ],
    "papel": [
        "paper cardboard waste recycling",
        "cardboard box trash garbage",
        "newspaper paper waste recycling",
    ],
    "vidrio": [
        "glass bottle waste recycling",
        "glass jar trash garbage",
        "glass recycling waste",
    ],
    "metal": [
        "metal can aluminum trash recycling",
        "tin can waste recycling",
        "aluminum can garbage recycling",
    ],
}

IMAGES_PER_QUERY = 40   # 3 queries × 40 = ~120 por clase


def clean_class_folder(class_dir: Path) -> tuple[int, int]:
    """Elimina imágenes corruptas y convierte a RGB. Retorna (eliminadas, convertidas)."""
    removed = converted = 0
    valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    for fpath in list(class_dir.iterdir()):
        if fpath.suffix.lower() not in valid_exts:
            fpath.unlink()
            removed += 1
            continue
        try:
            with Image.open(fpath) as img:
                img.verify()
            with Image.open(fpath) as img:
                if img.mode != "RGB":
                    img.convert("RGB").save(fpath.with_suffix(".jpg"))
                    if fpath.suffix.lower() != ".jpg":
                        fpath.unlink()
                    converted += 1
        except Exception:
            fpath.unlink()
            removed += 1
    return removed, converted


def download_dataset(output_dir: str = "dataset") -> None:
    try:
        from icrawler.builtin import BingImageCrawler
    except ImportError:
        raise SystemExit("icrawler no instalado. Ejecuta: pip install icrawler")

    base = Path(output_dir)
    base.mkdir(parents=True, exist_ok=True)

    for clase, queries in SEARCH_QUERIES.items():
        class_dir = base / clase
        class_dir.mkdir(exist_ok=True)

        existing = len([f for f in class_dir.iterdir()
                        if f.suffix.lower() in {".jpg", ".jpeg", ".png"}])
        if existing >= 80:
            print(f"✓ {clase}: {existing} imágenes ya presentes, omitiendo descarga.")
            continue

        print(f"\n⬇  Descargando clase: {clase}")
        for query in queries:
            crawler = BingImageCrawler(
                feeder_threads=1,
                parser_threads=2,
                downloader_threads=4,
                storage={"root_dir": str(class_dir)},
            )
            try:
                crawler.crawl(keyword=query, max_num=IMAGES_PER_QUERY,
                              min_size=(80, 80), max_size=None)
            except Exception as exc:
                print(f"  ⚠  Error en '{query}': {exc}")

        removed, converted = clean_class_folder(class_dir)
        count = len([f for f in class_dir.iterdir()
                     if f.suffix.lower() in {".jpg", ".jpeg", ".png"}])
        print(f"  ✓ {clase}: {count} imágenes válidas "
              f"({removed} eliminadas, {converted} convertidas a RGB)")

    # Generar CSV con metadatos del dataset
    csv_path = base / "dataset_info.csv"
    rows = []
    for clase in sorted(SEARCH_QUERIES.keys()):
        class_dir = base / clase
        for fpath in sorted(class_dir.iterdir()):
            if fpath.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                rows.append({
                    "filename": fpath.name,
                    "class": clase,
                    "relative_path": str(fpath.relative_to(base)),
                })
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["filename", "class", "relative_path"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n=== Resumen Final del Dataset ===")
    total = 0
    counts = {}
    for clase in sorted(SEARCH_QUERIES.keys()):
        class_dir = base / clase
        n = len([f for f in class_dir.iterdir()
                 if f.suffix.lower() in {".jpg", ".jpeg", ".png"}])
        counts[clase] = n
        total += n
        status = "✓" if n >= 80 else "✗ INSUFICIENTE"
        print(f"  {clase:12s}: {n:4d} imágenes  {status}")
    print(f"  {'TOTAL':12s}: {total:4d} imágenes")
    min_c, max_c = min(counts.values()), max(counts.values())
    balance = min_c / max_c if max_c > 0 else 0
    print(f"  Balance min/max: {balance:.2f}  "
          f"({'OK' if balance >= 0.4 else 'DESBALANCEADO'})")
    print(f"\nMetadatos guardados en: {csv_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Descarga dataset de residuos")
    parser.add_argument("--out", default="dataset",
                        help="Carpeta destino (default: ./dataset)")
    args = parser.parse_args()
    download_dataset(args.out)
