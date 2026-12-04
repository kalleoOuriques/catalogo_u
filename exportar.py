"""Combine o ranking de vendas com as fotos das variantes cadastradas no Estoque."""

import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from inventory.models import Product, Variant


ROOT = Path(__file__).resolve().parent
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_sheet(workbook, filename, strings):
    sheet = ElementTree.fromstring(workbook.read(f"xl/worksheets/{filename}.xml"))
    for row in sheet.findall(".//s:row", NS):
        if int(row.attrib["r"]) <= 4:
            continue
        values = {}
        for cell in row.findall("s:c", NS):
            value = cell.findtext("s:v", namespaces=NS)
            if value is not None:
                values[cell.attrib["r"].rstrip("0123456789")] = strings[int(value)] if cell.get("t") == "s" else value
        yield values


def image_url(value):
    url = urlsplit(value)
    return value if url.scheme == "https" and url.hostname else ""


with ZipFile(ROOT.parent / "Ranking_de_vendas_use048_181.xlsx") as workbook:
    strings = [
        "".join(item.itertext())
        for item in ElementTree.fromstring(workbook.read("xl/sharedStrings.xml")).findall("s:si", NS)
    ]
    ranking = list(read_sheet(workbook, "sheet2", strings))
    sold_variants = {
        (int(row["G"]), row["C"]): int(row["F"])
        for row in read_sheet(workbook, "sheet4", strings)
        if row.get("G") and row["D"] == "Vinculada"
    }

ids = {int(row["F"]) for row in ranking if row.get("F")}
products = Product.objects.filter(store__shopify_key="use048")
variants = defaultdict(list)
for variant in Variant.objects.filter(product_id__in=ids).select_related("product"):
    variants[variant.product_id].append(variant)
assert variants.keys() == ids
assert sum(int(row["D"]) for row in ranking) == 17535

items = []
for row in ranking:
    name, category = row["C"], row["B"]
    product_id = int(row["F"]) if row.get("F") else None
    photos = variants.get(product_id, [])
    photos.sort(key=lambda v: (-sold_variants.get((v.product_id, v.name), 0), not v.is_active, v.pk))
    colors = {}
    for variant in photos:
        url = image_url(variant.image_url)
        if url and variant.color:
            colors.setdefault(variant.color, {"name": variant.color, "image": url})
    product_image = image_url(photos[0].product.image_url) if photos else ""
    reference_image = False
    if not product_id:
        references = list(products.filter(name__iexact=name).exclude(shopify_handle=""))
        if len({product.shopify_handle for product in references}) == 1:
            active = [product for product in references if product.is_active]
            if len(active) == 1:
                product_image = image_url(active[0].image_url)
                reference_image = bool(product_image)
    items.append({
        "id": product_id or f"linha-{row['A']}",
        "name": re.sub(r"\s*\buse048\b", "", name, flags=re.IGNORECASE).strip(),
        "category": category,
        "image": next(iter(colors.values()), {}).get("image", product_image),
        "referenceImage": reference_image,
        "colors": list(colors.values()),
    })

assert len({item["id"] for item in items}) == len(items)
assert all(int(a["D"]) >= int(b["D"]) for a, b in zip(ranking, ranking[1:]))
category_order = (
    "Camiseta", "Camiseta Feminina", "Camiseta Oversized",
    "Moletom Canguru", "Moletom", "Bermuda", "Boné", "Camiseta Infantil",
)
available_categories = {item["category"] for item in items}
categories = [name for name in category_order if name in available_categories]
categories.extend(sorted(available_categories.difference(category_order)))

output = ROOT / "produtos.json"
data = {"categories": categories, "products": items}
output.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
print(f"{len(items)} produtos · {sum(bool(item['image']) for item in items)} com imagem · {output.name}")
