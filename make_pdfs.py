"""Regenerates the sample PDFs into ./sample-pdfs (needs: pip install reportlab, DejaVu fonts)."""
import os, sys, datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.styles import ParagraphStyle
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from demo_data import COMPANY, CONFIRMATIONS, PURCHASE_ORDERS, material, supplier

D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", D + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", D + "DejaVuSans-Bold.ttf"))
OUT = os.path.join(HERE, "sample-pdfs")
os.makedirs(OUT, exist_ok=True)

ACCENT = {"lumivald": colors.HexColor("#2F5D50"), "kesselbach": colors.HexColor("#8A1C1C"),
          "vilnora": colors.HexColor("#3B4C8C"), "saarepind": colors.HexColor("#7A5A16")}

def st(size=9, bold=False, color=colors.black, align=0, leading=None):
    return ParagraphStyle("s", fontName="Sans-Bold" if bold else "Sans", fontSize=size,
                          textColor=color, alignment=align, leading=leading or size * 1.35)

def fmt_num(x, lang, dec=2):
    s = f"{x:,.{dec}f}"
    if lang == "de":
        s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return s

def fmt_date(iso, lang):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%d.%m.%Y") if lang == "de" else d.strftime("%d %b %Y")

T = {
    "en": dict(title="ORDER CONFIRMATION", conf="Confirmation no.", date="Date", your_po="Your PO",
               cust="Customer", deliver="Delivery address", pos="Pos.", item="Item code", your_item="Your item no.",
               desc="Description", qty="Qty", unit="Unit", price="Unit price", total="Total", deldate="Delivery date",
               net="Net total", vat="VAT 24%", gross="Total EUR",
               thanks="Thank you for your order. Prices in EUR, excl. VAT. Delivery DAP Tallinn.",
               terms="Payment terms: 30 days net."),
    "de": dict(title="AUFTRAGSBESTÄTIGUNG", conf="AB-Nr.", date="Datum", your_po="Ihre Bestellung",
               cust="Kunde", deliver="Lieferadresse", pos="Pos.", item="Artikel-Nr.", your_item="Ihre Art.-Nr.",
               desc="Bezeichnung", qty="Menge", unit="ME", price="Einzelpreis", total="Gesamt", deldate="Liefertermin",
               net="Nettobetrag", vat="USt. 0% (innergem. Lieferung)", gross="Gesamtbetrag EUR",
               thanks="Vielen Dank für Ihren Auftrag. Preise in EUR. Lieferung DAP Tallinn.",
               terms="Zahlungsbedingungen: 30 Tage netto."),
}

def build(conf):
    po = next(p for p in PURCHASE_ORDERS if p["order_no"] == conf["order_no"])
    sup = supplier(po["supplier"])
    lang = sup["lang"]; t = T[lang]; accent = ACCENT[sup["key"]]
    doc = SimpleDocTemplate(f"{OUT}/{conf['file']}", pagesize=A4, leftMargin=18*mm, rightMargin=18*mm,
                            topMargin=16*mm, bottomMargin=16*mm,
                            title=f"{t['title']} {conf['conf_no']}", author=sup["name"])
    el = []
    header = Table([[Paragraph(sup["name"], st(15, True, accent)),
                     Paragraph(t["title"], st(13, True, accent, align=2))],
                    [Paragraph("<br/>".join(sup["address"] + [sup["email"]]), st(8, color=colors.grey)), ""]],
                   colWidths=[100*mm, 74*mm])
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 1), (-1, 1), 1.2, accent),
                                ("BOTTOMPADDING", (0, 1), (-1, 1), 8)]))
    el += [header, Spacer(1, 8*mm)]

    ref = Table([[Paragraph(f"<b>{t['conf']}:</b> {conf['conf_no']}", st()),],
                 [Paragraph(f"<b>{t['date']}:</b> {fmt_date(conf['date'], lang)}", st())],
                 [Paragraph(f"<b>{t['your_po']}:</b> {conf['order_no']}", st())]], colWidths=[70*mm])
    ref.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                             ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F6F6F6"))]))
    cust = Paragraph(f"<b>{t['cust']} / {t['deliver']}:</b><br/>" + "<br/>".join([COMPANY["name"]] + COMPANY["address"]), st())
    top = Table([[cust, ref]], colWidths=[104*mm, 70*mm])
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    el += [top, Spacer(1, 8*mm)]

    rows = [[Paragraph(f"<b>{h}</b>", st(8, color=colors.white)) for h in
             (t["pos"], t["item"], t["desc"], t["qty"], t["unit"], t["price"], t["total"], t["deldate"])]]
    net = 0
    for i, (sku, qty) in enumerate(po["rows"], start=1):
        m = material(sku); ov = conf["overrides"].get(sku, {})
        q = ov.get("qty", qty); p = ov.get("price", m["price"]); tot = q * p; net += tot
        rows.append([Paragraph(str(i * 10), st(8)), Paragraph(m["supplier_code"], st(8)),
                     Paragraph(f"{m.get('name_de', m['name']) if lang == 'de' else m['name']}<br/><font color='#666666'>{t['your_item']}: {sku}</font>", st(8)),
                     Paragraph(fmt_num(q, lang, 0 if float(q).is_integer() else 2), st(8, align=2)),
                     Paragraph({"pcs": "Stk" if lang == "de" else "pcs"}.get(m["uom"], m["uom"]), st(8)),
                     Paragraph(fmt_num(p, lang), st(8, align=2)), Paragraph(fmt_num(tot, lang), st(8, align=2)),
                     Paragraph(fmt_date(conf["delivery"], lang), st(8))])
    vat = 0 if lang == "de" else round(net * 0.24, 2)
    tbl = Table(rows, colWidths=[11*mm, 24*mm, 47*mm, 15*mm, 11*mm, 20*mm, 20*mm, 26*mm], repeatRows=1)
    tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), accent), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.lightgrey),
                             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    el += [tbl, Spacer(1, 4*mm)]
    totals = Table([[t["net"], fmt_num(net, lang)], [t["vat"], fmt_num(vat, lang)],
                    [t["gross"], fmt_num(net + vat, lang)]], colWidths=[50*mm, 25*mm], hAlign="RIGHT")
    totals.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Sans"), ("FONTSIZE", (0, 0), (-1, -1), 9),
                                ("FONTNAME", (0, 2), (-1, 2), "Sans-Bold"), ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                                ("LINEABOVE", (0, 2), (-1, 2), 0.8, colors.black)]))
    el += [totals, Spacer(1, 8*mm)]
    if conf.get("note"):
        el += [Paragraph(f"<b>Note:</b> {conf['note']}", st(9)), Spacer(1, 4*mm)]
    el += [Paragraph(t["thanks"], st(8, color=colors.grey)), Paragraph(t["terms"], st(8, color=colors.grey)),
           Spacer(1, 6*mm),
           Paragraph("Fictional sample document created for a demo. Not a real company.", st(6.5, color=colors.lightgrey))]
    doc.build(el)

for c in CONFIRMATIONS:
    build(c)
    print("built", c["file"])
