#!/usr/bin/env python3
"""
MSU Vize Raporu Sablonunun (IHA_Ariza_Teshisi_MSU_Proje_Raporu.docx)
BIREBIR siyah-beyaz akademik duzenini kullanarak:
- Section 0: Kapak (numarasiz)
- Section 1: On Kisim (lowerRoman: i - vi, her baslik kendi sayfasinda)
- Section 2: Ana Metin + Kaynakca (decimal: 1 - 11, KAYNAKCA = sayfa 11)
olmak uzere tam kapsamli final raporunu uretir.
"""

import os
import zipfile
import shutil
import re
import docx
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(BASE, "IHA_Ariza_Teshisi_MSU_Proje_Raporu.docx")
ASSETS = os.path.join(BASE, "results", "report_assets")
OUT_DOCX = os.path.join(BASE, "IHA_Hibrit_Gudum_MSU_Final_Raporu.docx")

BLACK = RGBColor(0, 0, 0)
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def clear_document_body(doc):
    body = doc.element.body
    for child in list(body):
        if not child.tag.endswith("sectPr"):
            body.remove(child)


def set_margins_msu(section):
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)


def set_pg_num(section, fmt=None, start=None, show_footer=True):
    section.different_first_page_header_footer = False
    section.header.is_linked_to_previous = False
    section.header.paragraphs[0].text = ""
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.text = ""
    if show_footer:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)
        r.font.color.rgb = BLACK
        r._r.extend([
            parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'),
            parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>'),
            parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>'),
            parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'),
        ])
    sectPr = section._sectPr
    old = sectPr.find(f"{{{W_NS}}}pgNumType")
    if old is not None:
        sectPr.remove(old)
    if fmt:
        start_attr = f' w:start="{start}"' if start is not None else ""
        pg_el = parse_xml(f'<w:pgNumType {nsdecls("w")} w:fmt="{fmt}"{start_attr}/>')
        cols = sectPr.find(f"{{{W_NS}}}cols")
        if cols is not None:
            cols.addprevious(pg_el)
        else:
            sectPr.append(pg_el)


def add_black_bottom_line(p, sz="6"):
    p._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="2" w:color="000000"/></w:pBdr>'
    ))


def set_bw_table_borders(table):
    table._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'</w:tblBorders>'
    ))


def p_text(doc, text="", size=10.5, bold=False, italic=False,
           align=WD_ALIGN_PARAGRAPH.JUSTIFY, sb=0, sa=4.0, ls=1.22,
           font="Times New Roman", pb=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(sb)
    pf.space_after = Pt(sa)
    pf.line_spacing = ls
    if pb:
        pf.page_break_before = True
    if text:
        r = p.add_run(text)
        r.font.name = font
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        r.font.color.rgb = BLACK
    return p


def add_major_title(doc, text, sb=2, sa=8, size=16, pb=False):
    p = p_text(doc, text, size=size, bold=True, align=WD_ALIGN_PARAGRAPH.RIGHT,
               sb=sb, sa=sa, ls=1.15, pb=pb)
    add_black_bottom_line(p, sz="8")
    return p


def add_sub_title(doc, text, sb=8, sa=3, size=12.0, pb=False):
    p = p_text(doc, text, size=size, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
               sb=sb, sa=sa, ls=1.15, pb=pb)
    p.paragraph_format.keep_with_next = True
    return p


def add_sub2_title(doc, text, sb=5, sa=2, size=10.5, pb=False):
    p = p_text(doc, text, size=size, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
               sb=sb, sa=sa, ls=1.15, pb=pb)
    p.paragraph_format.keep_with_next = True
    return p


def add_dot_entry(doc, left_text, page_str, indent_cm=0.0, size=10.5, sa=2.5, bold=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.left_indent = Cm(indent_cm)
    pf.space_before = Pt(0)
    pf.space_after = Pt(sa)
    pf.line_spacing = 1.15
    pf.tab_stops.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    r = p.add_run(f"{left_text}\t{page_str}")
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.bold = bold
    r.font.color.rgb = BLACK
    return p


def add_abbr_entry(doc, key, desc, size=10.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(2.6)
    pf.line_spacing = 1.15
    pf.left_indent = Cm(3.2)
    pf.first_line_indent = Cm(-3.2)
    pf.tab_stops.add_tab_stop(Cm(3.2), WD_TAB_ALIGNMENT.LEFT)
    rk = p.add_run(key + "\t")
    rk.font.name = "Times New Roman"
    rk.font.size = Pt(size)
    rk.bold = False
    rk.font.color.rgb = BLACK
    rd = p.add_run(desc)
    rd.font.name = "Times New Roman"
    rd.font.size = Pt(size)
    rd.font.color.rgb = BLACK


def add_table_caption(doc, text, sb=6, sa=2.5):
    p = p_text(doc, text, size=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
               sb=sb, sa=sa, ls=1.15)
    p.paragraph_format.keep_with_next = True
    return p


def prevent_row_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))


def set_cell_white_bg(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="000000" w:fill="FFFFFF"/>'))


def add_bw_table(doc, headers, rows, widths_cm=None, font_size=8.6, pad_pt=2.2):
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_bw_table_borders(tbl)
    prevent_row_split(tbl.rows[0])
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        set_cell_white_bg(cell)
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(pad_pt)
        p.paragraph_format.space_after = Pt(pad_pt)
        p.paragraph_format.line_spacing = 1.08
        r = p.add_run(str(h))
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.bold = True
        r.font.color.rgb = BLACK
        if widths_cm:
            cell.width = Cm(widths_cm[c_idx])
    for r_idx, row in enumerate(rows):
        prevent_row_split(tbl.rows[r_idx + 1])
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            set_cell_white_bg(cell)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(pad_pt)
            p.paragraph_format.space_after = Pt(pad_pt)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            r.font.color.rgb = BLACK
            if widths_cm:
                cell.width = Cm(widths_cm[c_idx])
    return tbl


def add_fig(doc, filename, width_cm, caption, sa=4):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(os.path.join(ASSETS, filename), width=Cm(width_cm))
    p_text(doc, caption, size=9.0, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
           sb=1, sa=sa, ls=1.12)


def add_eq(doc, eq_text):
    p = p_text(doc, eq_text, size=9.6, align=WD_ALIGN_PARAGRAPH.CENTER,
               sb=2.5, sa=2.5, ls=1.12, font="DejaVu Sans")
    return p


def add_code_bw(doc, title, code_text, font_size=6.1, pad_pt=2.0, ls=1.04):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_bw_table_borders(tbl)
    prevent_row_split(tbl.rows[0])
    cell = tbl.rows[0].cells[0]
    set_cell_white_bg(cell)
    cell.width = Cm(16.0)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(pad_pt)
    p.paragraph_format.space_after = Pt(pad_pt)
    p.paragraph_format.line_spacing = ls
    p.paragraph_format.left_indent = Cm(0.15)
    rt = p.add_run(f"# {title}\n")
    rt.font.name = "DejaVu Sans Mono"
    rt.font.size = Pt(font_size + 0.3)
    rt.bold = True
    rt.font.color.rgb = BLACK
    lines = code_text.strip().splitlines()
    for idx, line in enumerate(lines):
        rc = p.add_run(line + ("\n" if idx < len(lines) - 1 else ""))
        rc.font.name = "DejaVu Sans Mono"
        rc.font.size = Pt(font_size)
        rc.font.color.rgb = BLACK


def scrub_template_leftovers(docx_path):
    """Sablon ZIP icindeki gizli header/app.xml vize kalintilarini temizler."""
    tmp_path = docx_path + ".tmp"
    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/header1.xml":
                text = data.decode("utf-8", errors="ignore")
                text = re.sub(r"<w:t[^>]*>.*?</w:t>", "<w:t/>", text, flags=re.S)
                data = text.encode("utf-8")
            elif item.filename == "docProps/app.xml":
                text = data.decode("utf-8", errors="ignore")
                text = re.sub(
                    r"<vt:lpstr>[^<]*Arıza[^<]*</vt:lpstr>",
                    "<vt:lpstr>Koordinat ve Kamera Hibrit Güdümlü İHA Yaklaşma ve Önleme</vt:lpstr>",
                    text,
                )
                text = re.sub(r"<Pages>\d+</Pages>", "<Pages>18</Pages>", text)
                data = text.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp_path, docx_path)


def build():
    doc = docx.Document(TEMPLATE)
    clear_document_body(doc)

    # Belge ust verilerini (core_properties) vize kalintilarindan arindir
    cp = doc.core_properties
    cp.title = "Koordinat ve Kamera Hibrit Güdümlü İHA Yaklaşma ve Önleme — Final Proje Raporu"
    cp.subject = "İnsansız Hava Sistemleri Teknolojisi"
    cp.keywords = "İHA, PX4 SITL, Gazebo Harmonic, hibrit güdüm, IBVS, oransal seyrüsefer, PN, elektronik harp, GPS-denied"
    cp.author = "Ahmet Ezer"
    cp.last_modified_by = "Ahmet Ezer"
    cp.comments = ""

    # ================= SECTION 0: KAPAK (numarasiz) =================
    s0 = doc.sections[0]
    set_margins_msu(s0)
    set_pg_num(s0, show_footer=False)

    p_text(doc, "", sa=8)
    for txt, sz, bld, sa in [
        ("T.C.", 14, True, 3),
        ("MİLLÎ SAVUNMA ÜNİVERSİTESİ", 14, True, 3),
        ("ALPARSLAN SAVUNMA BİLİMLERİ VE MİLLÎ GÜVENLİK ENSTİTÜSÜ", 14, True, 36),
        ("KOORDİNAT VE KAMERA HİBRİT GÜDÜMLÜ İHA YAKLAŞMA VE ÖNLEME", 15, True, 10),
        ("PX4 SITL ve Gazebo Harmonic Ortamında Statik, 100 km/h Hareketli Araç\nve Karşıdan Yaklaşan İHA Senaryolarının Analizi", 12, False, 34),
        ("Ahmet EZER", 17, True, 32),
        ("İNSANSIZ HAVA SİSTEMLERİ TEKNOLOJİSİ", 14, False, 3),
        ("PROJE ÖDEVİ", 14, False, 30),
        ("ASKERÎ ELEKTRONİK SİSTEMLER MÜHENDİSLİĞİ ANA BİLİM DALI", 13.5, False, 3),
        ("ELEKTRONİK HARP YÜKSEK LİSANS PROGRAMI", 13.5, False, 32),
        ("Ders Sorumlusu", 14, False, 3),
        ("Dr. Öğr. Üyesi Süleyman TUNÇEL", 14, False, 36),
        ("ANKARA", 14, False, 3),
        ("Aralık 2026", 14, False, 0),
    ]:
        p_text(doc, txt, size=sz, bold=bld, align=WD_ALIGN_PARAGRAPH.CENTER,
               sb=1, sa=sa, ls=1.2)

    # ================= SECTION 1: ON KISIM (lowerRoman: i - vi, her biri ayri sayfa) =================
    s1 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_margins_msu(s1)
    set_pg_num(s1, fmt="lowerRoman", start=1, show_footer=True)

    # --- i: ICINDEKILER ---
    add_major_title(doc, "İÇİNDEKİLER", sb=0, sa=10, size=18)
    for txt, pg, ind in [
        ("KISALTMA LİSTESİ", "ii", 0.0),
        ("ŞEKİL LİSTESİ", "iii", 0.0),
        ("TABLO LİSTESİ", "iv", 0.0),
        ("ÖZET", "v", 0.0),
        ("ABSTRACT", "vi", 0.0),
        ("1 GİRİŞ", "1", 0.0),
        ("1.1 Amaç", "1", 0.55),
        ("1.2 Proje Kapsamı ve Senaryo Gereksinimleri", "1", 0.55),
        ("1.3 Kapsamın Sınırları", "1", 0.55),
        ("2 SİSTEM MİMARİSİ VE GÜDÜM ALGORİTMALARI", "2", 0.0),
        ("2.1 Geliştirme Ortamı ve Sistem Mimarisi", "2", 0.55),
        ("2.2 Güdüm Algoritmaları ve Matematiksel Model", "3", 0.55),
        ("2.2.1 Koordinat Çerçeveleri ve WGS84 ↔ ENU/NED Dönüşümü", "3", 1.1),
        ("2.2.2 Monoküler Kamera Modeli ve IBVS Kontrolcüsü", "3", 1.1),
        ("2.2.3 Pure Pursuit ve Oransal Seyrüsefer (PN + Lead-Intercept)", "4", 1.1),
        ("2.2.4 Elektronik Harp (GPS-Denied) Terminal Geçiş Mantığı", "4", 1.1),
        ("2.3 Yazılım Modülleri, Kod Yapısı ve Başlatıcı Düzenlemeleri", "5", 0.55),
        ("3 SİMÜLASYON SONUÇLARI VE DEĞERLENDİRME", "6", 0.0),
        ("3.1 Senaryo 1: Duba Yaklaşması (140 m, EH GPS-Jamming)", "6", 0.55),
        ("3.2 Senaryo 2: Bina Cephe Hedefi (155 m, Standoff)", "7", 0.55),
        ("3.3 Senaryo 3: 100 km/h Hareketli Araç (Pure Pursuit vs. PN + Kamera)", "8", 0.55),
        ("3.4 Senaryo 4: Karşıdan Yaklaşan İHA (160 m, Çift PX4)", "9", 0.55),
        ("3.5 Telemetri Analizi, Faz İstatistikleri ve Hata Değerlendirmesi", "10", 0.55),
        ("4 SONUÇ", "11", 0.0),
        ("KAYNAKÇA", "11", 0.0),
    ]:
        add_dot_entry(doc, txt, pg, indent_cm=ind, size=10.5, sa=3.0, bold=False)

    # --- ii: KISALTMA LISTESI ---
    add_major_title(doc, "KISALTMA LİSTESİ", sb=0, sa=12, size=18, pb=True)
    for k, v in [
        ("API", "Application Programming Interface — Uygulama programlama arayüzü"),
        ("CSV", "Comma-Separated Values — Virgülle ayrılmış telemetri kayıt biçimi"),
        ("EH / EW", "Elektronik Harp / Electronic Warfare"),
        ("EKF2", "Extended Kalman Filter 2 — PX4 genişletilmiş Kalman süzgeci"),
        ("ENU / NED", "East-North-Up / North-East-Down — Yerel koordinat çerçeveleri"),
        ("FOV / HFOV", "Field of View / Horizontal FOV — Kamera (yatay) görüş açısı"),
        ("GNSS / GPS", "Global Navigation Satellite System — Küresel uydu konumlama sistemi"),
        ("GUI / HUD", "Grafik Kullanıcı Arayüzü / Head-Up Display bindirmeli ekran"),
        ("HSV", "Hue-Saturation-Value — Renk uzayı segmentasyon modeli"),
        ("IBVS", "Image-Based Visual Servoing — Görüntü tabanlı görsel kontrol"),
        ("İHA / UAV", "İnsansız Hava Aracı / Unmanned Aerial Vehicle"),
        ("LOS / λ̇", "Line-of-Sight — Bakış açısı doğrusu ve açısal değişim hızı"),
        ("MAVLink", "Micro Air Vehicle Link — Telemetri ve komut haberleşme protokolü"),
        ("PN / TPN", "Proportional Navigation — Oransal seyrüsefer güdüm yasası"),
        ("RTF", "Real-Time Factor — Simülasyon gerçek zamanlılık oranı"),
        ("SDF", "Simulation Description Format — Gazebo dünya ve model tanım biçimi"),
        ("SITL", "Software in the Loop — Yazılım çevrimli simülasyon"),
        ("Vc", "Closing Velocity — Kapanma hızı (m/s)"),
        ("WGS84", "World Geodetic System 1984 — Küresel jeodezik referans sistemi"),
        ("WSL / WSLg", "Windows Subsystem for Linux / Linux GUI desteği"),
    ]:
        add_abbr_entry(doc, k, v, size=10.5)

    # --- iii: SEKIL LISTESI ---
    add_major_title(doc, "ŞEKİL LİSTESİ", sb=0, sa=12, size=18, pb=True)
    for s_txt, pg in [
        ("Şekil 2.1 PX4 SITL, Gazebo Harmonic, kamera algılama ve güdüm veri akış mimarisi", "2"),
        ("Şekil 2.2 Beş fazlı hibrit güdüm ve Elektronik Harp (GPS-Denied) durum makinesi", "4"),
        ("Şekil 3.1 Senaryo 1 (Duba): 4 adımda 3. şahıs Gazebo ve ön kamera HUD görüntüleri", "6"),
        ("Şekil 3.2 Senaryo 2 (Bina): 3 adımda 3. şahıs Gazebo ve ön kamera HUD görüntüleri", "7"),
        ("Şekil 3.3 Senaryo 3 (100 km/h Araç): Pure Pursuit ve PN+Kamera görünümleri", "8"),
        ("Şekil 3.4 Pure Pursuit (s3a) ile PN + Lead + Kamera (s3b) karşılaştırma grafikleri", "8"),
        ("Şekil 3.5 Senaryo 4 (Yaklaşan İHA): 3 adımda çift PX4 önleme görünümleri", "9"),
        ("Şekil 3.6 Dört senaryonun mesafe, Vc, LOS ve normalize piksel hatası grafikleri", "10"),
        ("Şekil 3.7 Dört senaryonun ENU düzlemindeki kuşbakışı uçuş yörüngeleri", "10"),
    ]:
        add_dot_entry(doc, s_txt, pg, size=10.2, sa=4.5)

    # --- iv: TABLO LISTESI ---
    add_major_title(doc, "TABLO LİSTESİ", sb=0, sa=12, size=18, pb=True)
    for t_txt, pg in [
        ("Tablo Ö.1 Dört senaryonun genel yaklaşma ve önleme başarım özeti", "v"),
        ("Tablo 1.1 Proje kapsamında istenen işlevler ve uygulamadaki karşılıkları", "1"),
        ("Tablo 2.1 Simülasyon ortamı bileşenleri ve iletişim arayüzleri", "2"),
        ("Tablo 2.2 Hedef sınıflarına ait HSV segmentasyon aralıkları", "3"),
        ("Tablo 2.3 Senaryo fizik parametreleri ve faz geçiş eşikleri", "4"),
        ("Tablo 2.4 Proje dizin yapısı ve yazılım modüllerinin görevleri", "5"),
        ("Tablo 2.5 Simülasyon ve başlatıcı (.cmd) düzenlemeleri", "5"),
        ("Tablo 3.1 Statik hedef senaryolarının (s1 ve s2) performans özeti", "7"),
        ("Tablo 3.2 Tüm senaryoların karşılaştırmalı simülasyon test sonuçları", "9"),
        ("Tablo 3.3 CSV kayıtlarından hesaplanan faz ve piksel hatası istatistikleri", "10"),
    ]:
        add_dot_entry(doc, t_txt, pg, size=10.2, sa=4.5)

    # --- v: OZET (Sablon gibi Tablo Ö.1 ile!) ---
    add_major_title(doc, "ÖZET", sb=0, sa=12, size=18, pb=True)
    p_text(doc,
           "Bu projede, İnsansız Hava Sistemleri Teknolojisi dersi kapsamında bir quadcopter insansız hava aracının "
           "(PX4 SITL, gz_x500_mono_cam) Gazebo Harmonic ortamında dört farklı taktik hedefe uzak menzilden (140–160 m) "
           "koordinat (GNSS) ve monoküler kamera (IBVS) hibrit güdümüyle otonom yaklaşma ve önleme başarımı incelenmiştir.",
           size=11, sa=6, ls=1.35)
    p_text(doc,
           "Her senaryo kendi bağımsız Gazebo dünyasında çalıştırılmış; ortak bir Python güdüm çekirdeği altında "
           "WGS84↔ENU/NED dönüşümleri, HSV renk/kontur tabanlı hedef tespiti, görüntü tabanlı görsel kontrol (IBVS), "
           "Saf Takip (Pure Pursuit) ve Oransal Seyrüsefer + Lead-Intercept (PN) yasaları uygulanmıştır. "
           "Elektronik Harp (EH) perspektifini yansıtmak amacıyla duba senaryosunda hedefe 24 m kala GNSS karıştırma/kesinti "
           "simüle edilerek son yaklaşma yalnızca pasif kamera güdümüyle tamamlanmıştır.",
           size=11, sa=6, ls=1.35)
    add_table_caption(doc, "Tablo Ö.1 Dört senaryonun genel yaklaşma ve önleme başarım özeti", sb=4, sa=3)
    add_bw_table(doc, ["Senaryo", "Başlangıç", "Min. Mesafe", "Maks. Vc", "Kamera Kilidi"], [
        ["s1 — Duba (EH GPS-Jamming)", "139,6 m", "5,42 m", "12,4 m/s", "%100,0"],
        ["s2 — Bina (Standoff)", "155,1 m", "11,91 m (5,91 m duvar)", "12,4 m/s", "%93,6"],
        ["s3a — 100 km/h Araç (Pure Pursuit)", "317,7 m", "74,71 m", "36,8 m/s", "%72,9"],
        ["s3b — 100 km/h Araç (PN + Kamera)", "317,8 m", "18,30 m", "32,4 m/s", "%61,9"],
        ["s4 — Yaklaşan İHA (Çift PX4)", "159,6 m", "5,38 m", "20,5 m/s", "%45,5"],
    ], widths_cm=[5.6, 2.5, 3.3, 2.3, 2.3], font_size=9.2, pad_pt=2.8)
    p_text(doc,
           "Sonuçlar; hibrit koordinat–kamera mimarisinin terminal GNSS kesintisine rağmen güvenli standoff yaklaşmayı "
           "sürdürebildiğini ve 100 km/h (27,78 m/s) hızla ilerleyen araçta PN + Lead-Intercept kullanımının Saf Takip "
           "algoritmasına kıyasla minimum yaklaşma mesafesini 4,1 kat düşürdüğünü göstermektedir. Tüm çalışmalar, "
           "otomatik CSV telemetri kayıtları, çift açılı ekran görüntüleri ve tek-tık Windows başlatıcıları (.cmd) ile "
           "GitHub deposuna hazır biçimde teslim klasöründe düzenlenmiştir.",
           size=11, sb=6, sa=8, ls=1.35)
    p_text(doc,
           "Anahtar kelimeler: İHA; PX4 SITL; Gazebo Harmonic; hibrit güdüm; IBVS; oransal seyrüsefer (PN); "
           "elektronik harp; GPS-denied yaklaşma.",
           size=10.5, bold=False, italic=True, sa=0, ls=1.25)

    # --- vi: ABSTRACT (Sablon gibi baslik + Ahmet EZER + metin) ---
    add_major_title(doc, "ABSTRACT", sb=0, sa=12, size=18, pb=True)
    p_text(doc, "Hybrid Coordinate and Camera-Guided UAV Approach and Interception", size=11.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, sa=2)
    p_text(doc, "Ahmet EZER", size=11, align=WD_ALIGN_PARAGRAPH.LEFT, sa=10)
    p_text(doc,
           "This project investigates a hybrid coordinate (GNSS) and monocular camera (Image-Based Visual Servoing, IBVS) "
           "guidance architecture for an autonomous quadrotor UAV (PX4 SITL, gz_x500_mono_cam) simulated in Gazebo Harmonic. "
           "Four distinct tactical targets are evaluated inside independent simulation worlds from long initial stand-off ranges "
           "(140–160 m) so that both midcourse GNSS guidance and terminal optical guidance phases can be clearly assessed.",
           size=11, sa=7, ls=1.38)
    p_text(doc,
           "In Scenario 1 (buoy, 140 m), electronic-warfare GNSS denial is injected during the final 24 m; the UAV successfully "
           "completes the approach solely with passive camera IBVS feedback, reaching 5.42 m with 100.0% camera lock. In Scenario 2 "
           "(building facade, 155 m), the UAV locks onto a high-contrast target panel and halts at a safe standoff distance of 5.91 m "
           "from the wall (11.91 m from building center). In Scenario 3 (100 km/h, 27.78 m/s moving vehicle), baseline Pure Pursuit "
           "lags behind with a minimum distance of 74.71 m, whereas Proportional Navigation (PN) combined with Lead-Intercept and "
           "camera locking achieves 18.30 m—a 4.1× improvement. In Scenario 4 (head-on approaching second PX4 UAV, 160 m), "
           "dual-vehicle MAVLink control achieves a 5.38 m intercept distance at 20.5 m/s peak closing velocity.",
           size=11, sa=7, ls=1.38)
    p_text(doc,
           "All control loops are synchronized to PX4 simulation time (time_boot_ms) to eliminate real-time-factor (RTF) drift. "
           "Every scenario logs CSV telemetry, saves dual-view (3rd-person Gazebo and onboard camera HUD) screenshots, and is "
           "wrapped with one-click Windows launchers (.cmd) for reproducible demonstration.",
           size=11, sa=10, ls=1.38)
    p_text(doc,
           "Keywords: UAV, PX4 SITL, Gazebo Harmonic, hybrid guidance, IBVS, proportional navigation, electronic warfare, GPS-denied.",
           size=10.5, italic=True, sa=0, ls=1.25)

    # ================= SECTION 2: ANA METIN & KAYNAKCA (decimal: 1 - 11) =================
    s2 = doc.add_section(WD_SECTION.NEW_PAGE)
    set_margins_msu(s2)
    set_pg_num(s2, fmt="decimal", start=1, show_footer=True)

    # --- SAYFA 1: 1 GIRIS ---
    add_major_title(doc, "1 GİRİŞ", sb=0, sa=8, size=18)
    add_sub_title(doc, "1.1 Amaç", sb=2, sa=3, size=13)
    p_text(doc,
           "İnsansız hava araçlarının (İHA) otonom hedefe yaklaşma, takip ve önleme görevleri; uzak menzilde küresel uydu "
           "navigasyon sistemi (GNSS) destekli koordinat güdümü ile yakın menzilde pasif elektro-optik/kamera tabanlı görsel "
           "güdümün (Image-Based Visual Servoing — IBVS) birlikte çalıştırılmasını gerektirir. Tek başına koordinat güdümü, "
           "Elektronik Harp (EH) ortamındaki karıştırma (jamming), aldatma (spoofing) veya GNSS sinyal kayıplarında başarısız "
           "olabilmektedir. Öte yandan tek başına kamera güdümü, hedef kameranın görüş alanı (FOV) dışında ya da çok uzakta "
           "bulunduğunda ilk yönlendirmeyi sağlamakta yetersiz kalır.",
           size=10.6, sa=5, ls=1.28)
    p_text(doc,
           "Bu final projesinin amacı; PX4 Autopilot yazılım çevrimli simülasyon (SITL) ve Gazebo Harmonic ortamında, "
           "uzak menzilden (140–160 m) başlayan dört farklı taktik hedef senaryosunu birbirinden bağımsız dünyalarda simüle "
           "ederek hibrit koordinat–kamera güdüm mimarisini, Oransal Seyrüsefer (PN) ile Saf Takip (Pure Pursuit) arasındaki "
           "başarım farkını ve GNSS kesintisi altında pasif kamera dayanıklılığını nicel telemetri verileriyle ortaya koymaktır.",
           size=10.6, sa=6, ls=1.28)

    add_sub_title(doc, "1.2 Proje Kapsamı ve Senaryo Gereksinimleri", sb=4, sa=2.5, size=13)
    add_table_caption(doc, "Tablo 1.1 Proje kapsamında istenen işlevler ve uygulamadaki karşılıkları", sb=2, sa=2.5)
    add_bw_table(doc, ["İstenen işlev", "Bu projedeki karşılığı"], [
        ["Duba yaklaşması (Senaryo 1)", "s1_buoy.sdf içinde 140 m mesafeden GNSS → Hibrit → son 24 m EH GPS-Jamming (yalnızca kamera IBVS) ile 5,42 m standoff duruş."],
        ["Bina yaklaşması (Senaryo 2)", "s2_building.sdf içinde 155 m mesafeden mavi cephe hedefine kilitlenip duvar yüzeyinden 5,91 m güvenli standoff."],
        ["100 km/h hareketli araç (Senaryo 3)", "s3_car.sdf içinde 27,78 m/s araç; Saf Takip (s3a: 74,71 m) vs. PN + Lead-Intercept + Kamera (s3b: 18,30 m)."],
        ["Karşıdan yaklaşan İHA (Senaryo 4)", "s4_drone.sdf içinde çift PX4 SITL (sysid 1 & 2), 160 m mesafeden 20,5 m/s kapanma hızında 5,38 m önleme."],
        ["Ayrı dünyalarda değerlendirme", "Her senaryo yalnızca kendi hedefini içeren izole Gazebo .sdf dosyasında çalıştırılmıştır."],
        ["Görsel ve sayısal kanıt", "Kontrol döngüsü hızında kaydedilen CSV telemetri günlükleri, 26 gerçek Gazebo/HUD ekran görüntüsü ve analiz grafikleri."],
        ["Kolay çalıştırma ve paylaşım", "Terminal komutu gerektirmeyen Windows .cmd tek-tık başlatıcıları ve GitHub uyumlu klasör düzeni."],
    ], widths_cm=[5.2, 10.8], font_size=9.0, pad_pt=2.5)

    add_sub_title(doc, "1.3 Kapsamın Sınırları", sb=6, sa=2.5, size=13)
    p_text(doc,
           "Geliştirilen sistem WSL2 Ubuntu 24.04 üzerinde çalışan yazılım çevrimli (SITL) bir simülasyon ortamıdır; fiziksel "
           "Pixhawk uçuş kontrol donanımı, gerçek radyo linki veya saha uçuş deneyi bu teslim kapsamında yer almamaktadır. "
           "Kamera hedef algılama modülü kontrollü ışık koşulları altında yüksek kontrastlı HSV renk ve kontur segmentasyonu "
           "ile gerçekleştirilmiştir. Gerçek dünyadaki kamuflajlı hedefler ve değişken aydınlatma şartları için derin öğrenme "
           "tabanlı (ör. YOLO) nesne algılama modelleri gelecek çalışma olarak önerilmektedir.",
           size=10.6, sa=0, ls=1.28)

    # --- SAYFA 2: 2 SISTEM MIMARISI VE GELISTIRME ORTAMI ---
    add_major_title(doc, "2 SİSTEM MİMARİSİ VE GÜDÜM ALGORİTMALARI", sb=0, sa=8, size=16, pb=True)
    add_sub_title(doc, "2.1 Geliştirme Ortamı ve Sistem Mimarisi", sb=2, sa=3, size=13)
    p_text(doc,
           "Simülasyon mimarisi gereksiz yazılım katmanlarından kaçınmak amacıyla ROS 2 kullanılmadan hafif, yüksek kararlılıklı "
           "ve kolay tekrarlanabilir bir yapıda tasarlanmıştır. Fizik motoru, dünya geometrisi, hareketli hedef güncellemesi ve "
           "kamera sensörü simülasyonu Gazebo Harmonic (gz-sim 8.16.0) tarafından yürütülmektedir. Uçuş dinamiği, durum kestirimi "
           "(EKF2) ve alt seviye tutum/hız kontrol döngüleri ise PX4 Autopilot SITL (gz_x500_mono_cam, airframe 4010; Senaryo 4’te "
           "hedef araç olarak ek gz_x500, airframe 4001) tarafından sağlanmaktadır.",
           size=10.3, sa=5, ls=1.28)
    p_text(doc,
           "Python tabanlı güdüm düğümü iki ayrı gerçek zamanlı iletişim hattını birleştirir: (1) gz.transport13 aboneliği üzerinden "
           "1280×960 çözünürlüklü 30 Hz RGB kamera görüntüleri ve 3. şahıs gözlem kamerası (observer_cam) akışı; (2) pymavlink "
           "üzerinden UDP 14540/14541 portlarında Offboard hız+yaw komutları ve GLOBAL_POSITION_INT / ATTITUDE telemetri akışı. "
           "Başlangıç testlerinde duvar saati (time.monotonic) kullanıldığında Gazebo gerçek zamanlılık faktörü (RTF) dalgalanmalarının "
           "100 km/h aracı görece aşırı hızlandırdığı tespit edilmiş; tüm kontrol döngüleri PX4 simülasyon saatine (time_boot_ms) "
           "senkronize edilerek fiziksel tutarlılık garanti altına alınmıştır.",
           size=10.3, sa=5, ls=1.28)

    add_fig(doc, "fig_arch_system.png", 15.8,
            "Şekil 2.1 PX4 SITL, Gazebo Harmonic, kamera algılama (IBVS) ve hibrit güdüm çekirdeği veri akış mimarisi.", sa=6)

    add_table_caption(doc, "Tablo 2.1 Simülasyon ortamı bileşenleri ve iletişim arayüzleri", sb=4, sa=2.5)
    add_bw_table(doc, ["Bileşen", "Sürüm / Yapı", "Arayüz / Port / Topic", "Görevi"], [
        ["İşletim Sistemi", "WSL2 Ubuntu 24.04.5 LTS", "WSLg (DISPLAY=:0)", "PX4, Gazebo ve OpenCV çalışma ortamı"],
        ["Uçuş Kontrol", "PX4 SITL v1.18 (beta)", "UDP 14540 (İHA-1) / 14541 (İHA-2)", "EKF2, Offboard hız ve yaw kontrolü"],
        ["Fizik Simülatörü", "Gazebo Harmonic 8.16.0", "/world/<sc>/set_pose", "3B sahne, araç (27,78 m/s) ve beacon"],
        ["Ön Kamera", "mono_cam (1280×960)", ".../sensor/camera/image (30 Hz)", "HFOV = 1,74 rad, OpenCV IBVS girişi"],
        ["Gözlem Kamerası", "observer_cam (1280×720)", "/observer/image (15 Hz)", "Rapor için 3. şahıs dış sahne kaydı"],
        ["Görüntü İşleme", "OpenCV 5.1.0 + NumPy", "Python gz.transport13", "HSV segmentasyon, kontur ve LOS hesabı"],
        ["Haberleşme", "pymavlink >= 2.4.40", "MAVLink 2 (Offboard)", "GLOBAL_POSITION_INT, SET_POSITION_TARGET"],
    ], widths_cm=[3.2, 3.8, 4.6, 4.4], font_size=8.3, pad_pt=2.5)

    # --- SAYFA 3: 2.2.1 & 2.2.2 KOORDINAT DONUSUMLERI & KAMERA IBVS ---
    add_sub_title(doc, "2.2 Güdüm Algoritmaları ve Matematiksel Model", sb=0, sa=3, size=13, pb=True)

    add_sub2_title(doc, "2.2.1 Koordinat Çerçeveleri ve WGS84 ↔ ENU/NED Dönüşümü", sb=3, sa=2, size=11)
    p_text(doc,
           "Gazebo Harmonic dünyası doğu–kuzey–yukarı (ENU: x=Doğu, y=Kuzey, z=Yukarı) eksen takımını kullanırken, PX4 MAVLink "
           "Offboard hız komutları kuzey–doğu–aşağı (NED: v_N=Kuzey, v_E=Doğu, v_D=Aşağı) eksen takımında ve WGS84 enlem/boylam "
           "(ϕ, λ) koordinatlarıyla haberleşir. Küresel Dünya yarıçapı R = 6.371.000 m ve ev noktası (ϕ₀, λ₀) = (47,397971°, 8,546164°) "
           "referans alınarak yapılan yerel teğet düzlem (Equirectangular) dönüşümü aşağıdaki gibidir:",
           size=10.2, sa=3, ls=1.28)
    add_eq(doc, "x_E = (λ − λ₀) · R · cos(ϕ₀) ,     y_N = (ϕ − ϕ₀) · R ,     v_D = −v_U")
    p_text(doc,
           "Uzak menzilde (hedef kamerada henüz kilitlenmeden önce) İHA’nın yatay konum hatası ΔE = x_T − x_E ve ΔN = y_T − y_N "
           "hesaplanır; burun yönelimi (yaw) hedef kerterizine ψ = atan2(ΔE, ΔN) şeklinde ayarlanarak kamera görüş ekseni hedefe "
           "doğrultulur. Böylece orta menzil GNSS güdümü, hedefi güvenli ve hızlı biçimde kameranın FOV konisine taşır.",
           size=10.2, sa=6, ls=1.28)

    add_sub2_title(doc, "2.2.2 Monoküler Kamera Modeli ve Görüntü Tabanlı Görsel Kontrol (IBVS)", sb=4, sa=2, size=11)
    p_text(doc,
           "Avcı İHA’nın burnunda sabit monteli monoküler kamera (W = 1280, H = 960, HFOV = 1,74 rad ≈ 99,7°) için eşdeğer "
           "pinhole odak uzaklığı f_x = W / (2 · tan(HFOV/2)) ≈ 538 pikseldir. Gelen RGB kareler OpenCV ile BGR ve ardından "
           "HSV (Renk–Doygunluk–Parlaklık) uzayına dönüştürülür; senaryoya özgü renk eşikleriyle ikili maske oluşturulur ve "
           "5×5 yapısal elemanlı morfolojik açma/kapama (open/close) işlemleriyle gürültüler elenir.",
           size=10.2, sa=4, ls=1.28)
    p_text(doc,
           "Alanı en az 25 piksel² olan en büyük dış konturun sınırlayıcı dikdörtgen merkezinden (c_x, c_y) normalize görüntü "
           "hataları (e_u, e_v ∈ [−1, +1]), yatay bakış açısı (LOS) sapması λ_cam ve alçak geçiren filtreli (α = 0,7) LOS "
           "açısal değişim hızı λ̇ hesaplanır:",
           size=10.2, sa=3, ls=1.28)
    add_eq(doc, "e_u = (c_x − W/2) / (W/2) ,     λ_cam = atan( e_u · tan(HFOV/2) )")
    add_eq(doc, "λ̇_k = 0,7 · λ̇_(k−1) + 0,3 · clip( (λ_cam,k − λ_cam,k−1) / Δt , −2,5 , +2,5 )")
    add_eq(doc, "ψ_cmd = ψ + 0,85 · λ_cam ,     v_sağ = clip( 5,5 · e_u + 1,8 · λ̇ , −4,0 , +4,0 )")
    p_text(doc,
           "Burada 5,5·e_u terimi hedefi görüntü merkezine çeken oransal (P) görsel servo bileşenini, 1,8·λ̇ terimi ise "
           "yanal savrulmayı bastıran türev/LOS sönümleme bileşenini oluşturur. Gövde eksenindeki ileri (v_fwd) ve yanal "
           "(v_sağ) hızlar ψ_cmd açısıyla NED çerçevesine döndürülerek PX4’e iletilir. Hedef alan oranı "
           "(area_ratio = A_kontur / (W·H)) derinlik kestirimi gerektirmeden yakınlık göstergesi olarak kullanılır.",
           size=10.2, sa=6, ls=1.28)

    add_table_caption(doc, "Tablo 2.2 Hedef sınıflarına ait HSV segmentasyon aralıkları (OpenCV H:0–180, S/V:0–255)", sb=3, sa=2.5)
    add_bw_table(doc, ["Hedef Sınıfı", "Alt Sınır (H, S, V)", "Üst Sınır (H, S, V)", "Gazebo Renk / Boyut", "Tipik Kilit Menzili"], [
        ["s1 — Duba", "(0,120,90) ve (165,120,90)", "(16,255,255) ve (180,255,255)", "Turuncu-Kırmızı / r=0,9 m, h=2,6 m", "~120 m (yüksek kontrast)"],
        ["s2 — Bina panosu", "(96, 110, 75)", "(128, 255, 255)", "Mavi cephe / 4,5 × 4,5 m pano", "~145 m (geniş yüzey)"],
        ["s3 — 100 km/h araç", "(18, 120, 100)", "(36, 255, 255)", "Sarı gövde / 4,8 × 2,2 × 2,0 m", "~45–95 m (bakış açısına bağlı)"],
        ["s4 — Yaklaşan İHA", "(138, 100, 90)", "(168, 255, 255)", "Macenta işaretçi / r=0,65 m küre", "~67 m (açık gökyüzü kontrastı)"],
    ], widths_cm=[2.8, 3.8, 3.8, 3.3, 2.3], font_size=8.0, pad_pt=2.6)

    # --- SAYFA 4: 2.2.3 PN vs PP & 2.2.4 EH JAMMING & FSM ---
    add_sub2_title(doc, "2.2.3 Pure Pursuit ve Oransal Seyrüsefer (PN + Lead-Intercept)", sb=0, sa=2, size=11, pb=True)
    p_text(doc,
           "Senaryo 3’te hedef araç 100 km/h (27,78 m/s) sabit hızla ilerlerken Avcı quadcopterin güvenli yatay hız sınırı "
           "16,5 m/s düzeyindedir. Saf Takip (Pure Pursuit) yasası v_cmd = v_max · (r / |r|) şeklinde her an hedefin mevcut "
           "konumuna yönelir. Bu yaklaşım, araç yanal eksenden geçip gittikten sonra kuyruk takibine düşerek hız açığı nedeniyle "
           "hedefe yetişemez.",
           size=10.0, sa=3.5, ls=1.24)
    p_text(doc,
           "Buna karşılık Oransal Seyrüsefer (Proportional Navigation — PN) ve önleme noktası (Lead-Intercept) birleşimi, "
           "hedefin gelecekteki konumunu tahmin ederek kestirme yörünge üretir. Göreli konum r = p_T − p_M ve göreli hız "
           "v_rel = v_T − v_M üzerinden kapanma hızı Vc, 2B LOS dönme hızı ω_z ve tahmini kesişme süresi t_go hesaplanır:",
           size=10.0, sa=2.5, ls=1.24)
    add_eq(doc, "Vc = −(r · v_rel) / |r| ,     ω_z = (r_x · v_ry − r_y · v_rx) / |r|² ,     t_go = |r| / max(v_max, Vc, 6)")
    add_eq(doc, "p_pred = p_T + 0,88 · v_T · t_go ,     a_PN = N · max(|Vc|, 8) · ω_z   (N = 3,8–4,0)")
    p_text(doc,
           "Navigasyon sabiti N = 3,8 (s3b) ve N = 4,0 (s4) seçilerek yanal ivme talebi ile tepki hızı arasında dengeli sönüm "
           "sağlanmıştır. Kamera hedefe kilitlendiğinde (s3b: d < 45 m; s4: d < 67 m), burun açısı kamera LOS hatasıyla hassaslaştırılır.",
           size=10.0, sa=5, ls=1.24)

    add_sub2_title(doc, "2.2.4 Elektronik Harp (GPS-Denied) Terminal Geçiş Mantığı", sb=2, sa=2, size=11)
    p_text(doc,
           "Elektronik Harp senaryolarında hedef çevresinde konuşlu GNSS karıştırıcılar (jammer) son yaklaşma fazında uydu "
           "konum bilgisini kullanılamaz hâle getirebilir. Senaryo 1’de (duba) 24 m mesafe eşiğinde koordinat güdümü bilerek "
           "devre dışı bırakılır. İHA kalan mesafede hedef konumuna (x_T, y_T) ait hiçbir GPS verisi kullanmadan yalnızca "
           "kameradaki piksel sapması (e_u, e_v), LOS açısı ve hedef alan oranı (area_ratio ≥ %6,5) ile terminal duruşu tamamlar.",
           size=10.0, sa=4, ls=1.24)

    add_fig(doc, "fig_arch_fsm.png", 15.6,
            "Şekil 2.2 Beş fazlı hibrit güdüm ve Elektronik Harp (GPS-Denied) durum makinesi.", sa=4)

    add_table_caption(doc, "Tablo 2.3 Senaryo fizik parametreleri ve faz geçiş eşikleri", sb=2, sa=2)
    add_bw_table(doc, ["Parametre", "s1 (Duba)", "s2 (Bina)", "s3a / s3b (Araç)", "s4 (Yaklaşan İHA)"], [
        ["Başlangıç mesafesi", "140 m (Doğu)", "155 m (çapraz)", "160 m yan / 318 m 3B", "160 m (kafa kafaya)"],
        ["Seyir irtifası (m)", "3,5 → 2,5", "11,0", "8,5 → 5,0", "12,0 (her iki İHA)"],
        ["Kamera kilit eşiği", "52 m", "60 m", "45 m (yalnızca s3b)", "Aktif kilit (~67 m)"],
        ["EH GPS kesinti eşiği", "24 m (aktif)", "Yok (standoff)", "Yok (hareketli)", "Yok (çift PX4)"],
        ["Azami hız / N sabiti", "12,5 m/s / —", "12,5 m/s / —", "16,5 m/s / N=3,8", "12,0+9,0 m/s / N=4,0"],
        ["Duruş / önleme kriteri", "d ≤ 4,5 m / alan ≥ %6,5", "d ≤ 12 m (6 m duvar)", "d ≤ 5 m / geçiş", "d ≤ 5,5 m güvenli geçiş"],
    ], widths_cm=[3.5, 3.0, 3.1, 3.3, 3.1], font_size=7.9, pad_pt=2.3)

    # --- SAYFA 5: 2.3 YAZILIM MODULLERI, KOD YAPISI VE BASLATICILAR ---
    add_sub_title(doc, "2.3 Yazılım Modülleri, Kod Yapısı ve Başlatıcı Düzenlemeleri", sb=0, sa=1.5, size=12.0, pb=True)
    p_text(doc,
           "Proje, GitHub’a doğrudan yüklenebilir modüler yapıda düzenlenmiştir. Aşağıdaki iki tabloda dizin yapısı ve "
           "geliştirme sırasında tespit edilerek çözülen başlatıcı / simülasyon zamanı düzenlemeleri özetlenmiştir.",
           size=9.3, sa=2, ls=1.16)

    add_table_caption(doc, "Tablo 2.4 Proje dizin yapısı ve yazılım modüllerinin görevleri", sb=1, sa=1.2)
    add_bw_table(doc, ["Dosya / Klasör", "Görev ve İçerik"], [
        ["worlds/s1_buoy.sdf … s4_drone.sdf", "Her senaryo için bağımsız Gazebo Harmonic dünyası ve 3. şahıs observer_cam"],
        ["src/guidance_core.py", "WGS84↔ENU dönüşümü, HSV+IBVS CameraTracker, Pure Pursuit, PN+Lead yasaları"],
        ["src/px4_bridge.py", "pymavlink Offboard istemcisi (sim_time_s senkronu) ve gz.transport13 set_pose köprüsü"],
        ["src/scenarios.py", "s1–s4 koşum döngüleri, CSV telemetri kaydı ve PNG ekran görüntüsü alma"],
        ["src/generate_report_assets.py", "CSV ve ekran görüntülerinden mimari diyagram, grid ve grafik üretimi"],
        ["run_scenario.sh / Baslat_*.cmd", "Ubuntu başlatıcısı ve terminal gerektirmeyen 6 Windows tek-tık kısayolu"],
    ], widths_cm=[5.6, 10.4], font_size=7.6, pad_pt=1.4)

    add_table_caption(doc, "Tablo 2.5 Simülasyon ve başlatıcı (.cmd) düzenlemeleri", sb=3, sa=1.2)
    add_bw_table(doc, ["Karşılaşılan Sorun", "Uygulanan Teknik Çözüm"], [
        ["gz_env.sh’nin PX4_GZ_WORLDS yolunu ezmesi", "Gazebo sunucusu standalone başlatılıp PX4’e PX4_GZ_STANDALONE=1 ile bağlandı."],
        ["RTF düşüşünün 100 km/h aracı hızlandırması", "Duvar saati yerine GLOBAL_POSITION_INT.time_boot_ms simülasyon saati kullanıldı."],
        [".cmd başlatıcılarda bash -lc tırnak hatası", "CRLF satır sonu ve doğrudan wsl.exe -- /home/ahmet/final_proje/run_scenario.sh çağrısı."],
        ["Kamera topic yarış durumu (race condition)", "subscribe_cameras() içinde x500_mono_cam doğana kadar 35 s bekleme döngüsü eklendi."],
    ], widths_cm=[5.8, 10.2], font_size=7.6, pad_pt=1.4)

    p_text(doc, "Güdüm çekirdeğindeki üç ana algoritmanın (PN, IBVS ve HSV tespiti) Python uygulamaları aşağıdadır:", size=9.0, sb=3, sa=1.5, ls=1.12)
    add_code_bw(doc, "src/guidance_core.py — Oransal Seyrüsefer (PN) + Lead-Intercept", """
def proportional_navigation_intercept(uav_enu, uav_vel_ne, tgt_enu, tgt_vel_ne,
                                      uav_alt, tgt_alt, N=3.8, vmax_xy=16.5, vmax_z=3.5):
    rx, ry = tgt_enu[0] - uav_enu[0], tgt_enu[1] - uav_enu[1]
    r = math.hypot(rx, ry)
    vx_rel, vy_rel = tgt_vel_ne[1] - uav_vel_ne[1], tgt_vel_ne[0] - uav_vel_ne[0]
    vc = -(rx * vx_rel + ry * vy_rel) / r              # Kapanma hizi Vc
    omega_z = (rx * vy_rel - ry * vx_rel) / (r * r)    # LOS acisal hizi
    t_go = min(8.0, r / max(vmax_xy, vc, 6.0))
    pred_x = tgt_enu[0] + tgt_vel_ne[1] * t_go * 0.88
    pred_y = tgt_enu[1] + tgt_vel_ne[0] * t_go * 0.88
    dx_p, dy_p = pred_x - uav_enu[0], pred_y - uav_enu[1]
    dp = max(0.5, math.hypot(dx_p, dy_p))
    base_ve, base_vn = vmax_xy * (dx_p / dp), vmax_xy * (dy_p / dp)
    a_pn = N * max(abs(vc), 8.0) * omega_z             # a_PN = N * Vc * lambda_dot
    ve_cmd = base_ve + a_pn * (-ry / r) * 0.28
    vn_cmd = base_vn + a_pn * (rx / r) * 0.28
    vn_cmd, ve_cmd, vd_cmd = clip_vec3(vn_cmd, ve_cmd, -1.4*(tgt_alt-uav_alt), vmax_xy, vmax_z)
    return vn_cmd, ve_cmd, vd_cmd, math.atan2(rx, ry), vc, omega_z
""", font_size=6.1, pad_pt=1.8, ls=1.03)
    p_text(doc, "", size=2, sa=1.8, ls=1.0)
    add_code_bw(doc, "src/guidance_core.py — Pasif Kamera IBVS (EH GPS-Denied)", """
def camera_ibvs_velocity(uav_yaw_rad, cam_res, target_speed_fwd, uav_alt, target_alt_or_v=None):
    err_u, err_v = cam_res["err_u"], cam_res["err_v"]
    los_angle, los_rate = cam_res["los_angle"], cam_res["los_rate"]
    desired_yaw = uav_yaw_rad + 0.85 * los_angle
    v_right = max(-4.0, min(4.0, 5.5 * err_u + 1.8 * los_rate))
    vn = target_speed_fwd * math.cos(desired_yaw) - v_right * math.sin(desired_yaw)
    ve = target_speed_fwd * math.sin(desired_yaw) + v_right * math.cos(desired_yaw)
    vd = -max(-2.2, min(2.2, 1.3 * (target_alt_or_v - uav_alt))) if target_alt_or_v else 2.2 * err_v
    return vn, ve, vd, desired_yaw
""", font_size=6.1, pad_pt=1.8, ls=1.03)
    p_text(doc, "", size=2, sa=1.8, ls=1.0)
    add_code_bw(doc, "src/guidance_core.py — HSV Segmentasyon & LOS Acisi", """
mask = np.zeros((h, w), dtype=np.uint8)
for lo, hi in HSV_PROFILES[profile_key]:
    mask = cv2.bitwise_or(mask, cv2.inRange(hsv, np.array(lo), np.array(hi)))
mask = cv2.morphologyEx(cv2.morphologyEx(mask, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
best = max(contours, key=cv2.contourArea)
if cv2.contourArea(best) >= 25.0:
    x, y, bw, bh = cv2.boundingRect(best)
    err_u = ((x + bw * 0.5) - w * 0.5) / (w * 0.5)
    los_angle = math.atan(err_u * math.tan(CAM_HFOV_RAD * 0.5))
""", font_size=6.1, pad_pt=1.8, ls=1.03)

    # --- SAYFA 6: 3.1 SENARYO 1 — DUBA (4 ADIM x 2 = 8 GORUNTU) ---
    add_major_title(doc, "3 SİMÜLASYON SONUÇLARI VE DEĞERLENDİRME", sb=0, sa=6, size=15, pb=True)
    add_sub_title(doc, "3.1 Senaryo 1: Duba Yaklaşması (140 m, EH GPS-Jamming)", sb=2, sa=2.5, size=12)
    p_text(doc,
           "İlk senaryoda Avcı İHA (0, 0, 3,5 m) noktasından kalkarak 140 m doğudaki turuncu-kırmızı dubaya yönelmiştir. "
           "İlk 88 m boyunca (139,6 m → 52 m; 741 örnek) GNSS orta menzil güdümüyle 12,4 m/s hıza ulaşılmış; 52 m’de "
           "Hibrit (GNSS + Kamera) moda geçilmiştir (226 örnek). Hedefe 24 m kala GNSS karıştırma/kesinti etkinleştirilmiş "
           "ve son 312 örnek boyunca yalnızca pasif kamera IBVS verisiyle 5,42 m standoff mesafede durulmuştur. "
           "Tüm uçuş boyunca kamera kilidi %100,0 (1279/1279) olup son %30 kilitli örnekte ort. |err_u| = 0,003 ölçülmüştür.",
           size=9.8, sa=3, ls=1.22)
    add_fig(doc, "fig_s1_grid.png", 16.0,
            "Şekil 3.1 Senaryo 1 (Duba): (a) GNSS orta menzil (119,9 m), (b) Hibrit kilit, (c) EH GPS-Jamming (13,9 m) ve (d) terminal standoff (5,4 m) aşamalarında 3. şahıs Gazebo ve ön kamera HUD görüntüleri.")

    # --- SAYFA 7: 3.2 SENARYO 2 — BINA (3 ADIM x 2 = 6 GORUNTU) ---
    add_sub_title(doc, "3.2 Senaryo 2: Bina Cephe Hedefi (155 m, Standoff)", sb=0, sa=2.5, size=12.5, pb=True)
    p_text(doc,
           "İkinci senaryoda s2_building.sdf dünyasında İHA (0, 0, 11,0 m) konumundan 155,1 m çapraz mesafedeki binanın "
           "(150, 40, 11 m) batı/güney cephesindeki mavi hedef panosuna (4,5 × 4,5 m) ilerlemiştir. İlk 777 örnekte GNSS "
           "orta menzil güdümü uygulanmış; 60 m kala hibrit kamera kilidine geçilerek (410 örnek) cephe hedefi kadrajın "
           "ortasına oturtulmuş ve bina merkezine 11,91 m (ön duvar yüzeyine 5,91 m) güvenli standoff mesafede çarpışmasız "
           "duruş gerçekleştirilmiştir (kamera kilit oranı: %93,6; süre: 14,1 s; son %30 ort. |err_u|: 0,007).",
           size=9.9, sa=3.5, ls=1.24)
    add_fig(doc, "fig_s2_grid.png", 15.8,
            "Şekil 3.2 Senaryo 2 (Bina): (a) GNSS orta menzil (~110 m), (b) mavi cephe hibrit kamera kilidi (~55 m) ve (c) 5,91 m duvar önü terminal standoff görüntüleri.", sa=5)
    add_table_caption(doc, "Tablo 3.1 Statik hedef senaryolarının (s1 ve s2) performans özeti", sb=4, sa=2.5)
    add_bw_table(doc, ["Senaryo", "Başlangıç", "Son / Min. Mesafe", "Maks. Vc", "Süre (sim)", "Kamera Kilidi", "EH GPS-Denied"], [
        ["s1 — Duba", "139,6 m", "5,42 m (standoff)", "12,4 m/s", "15,2 s", "%100,0 (1279/1279)", "Son 24 m aktif"],
        ["s2 — Bina", "155,1 m", "11,91 m (5,91 m duvar)", "12,4 m/s", "14,1 s", "%93,6 (1111/1187)", "Kapalı (standoff)"],
    ], widths_cm=[2.2, 1.9, 3.2, 1.8, 1.8, 2.8, 2.3], font_size=8.2, pad_pt=2.5)

    # --- SAYFA 8: 3.3 SENARYO 3 — 100 km/h HAREKETLI ARAC ---
    add_sub_title(doc, "3.3 Senaryo 3: 100 km/h Hareketli Araç (Pure Pursuit vs. PN + Kamera)", sb=0, sa=2.5, size=12, pb=True)
    p_text(doc,
           "Üçüncü senaryoda x = 160 m otoyol hattında y₀ = −275 m noktasından kuzeye doğru 100 km/h (27,78 m/s) sabit hızla "
           "ilerleyen sarı araca yaklaşım iki farklı güdüm yasasıyla test edilmiştir. Quadcopter hız limiti (16,5 m/s) araç "
           "hızının altında olduğundan Saf Takip (s3a — Pure Pursuit) başlangıçta güneye doğru kavis çizerek kuyrukta kalmış "
           "ve araç geçip giderken en fazla 74,71 m mesafeye yaklaşabilmiştir. Buna karşılık Oransal Seyrüsefer + Lead-Intercept "
           "+ Kamera (s3b) ilk andan itibaren gelecekteki kesişme noktasına yönelerek minimum mesafeyi 18,30 m’ye indirmiş "
           "(4,1 kat iyileşme) ve 655 örnekte terminal kamera kilidiyle aracı takip etmiştir.",
           size=9.7, sa=2.5, ls=1.2)
    add_fig(doc, "fig_s3_grid.png", 15.3,
            "Şekil 3.3 Senaryo 3 (100 km/h Araç): (a) Pure Pursuit (s3a), (b) PN orta menzil (s3b) ve (c) PN+kamera kilit (39,9 m) görünümleri.", sa=3)
    add_fig(doc, "fig_s3_compare.png", 15.5,
            "Şekil 3.4 Pure Pursuit (s3a) ve PN + Lead + Kamera (s3b) mesafe–zaman ve kuşbakışı yörünge karşılaştırması.", sa=0)

    # --- SAYFA 9: 3.4 SENARYO 4 — YAKLASAN IHA ---
    add_sub_title(doc, "3.4 Senaryo 4: Karşıdan Yaklaşan İHA (160 m, Çift PX4)", sb=0, sa=2.5, size=12.5, pb=True)
    p_text(doc,
           "Dördüncü senaryoda aynı Gazebo dünyasında (s4_drone.sdf) iki bağımsız PX4 uçuş kontrol örneği (Avcı İHA-1: sysid=1, "
           "UDP 14540; Hedef İHA-2: sysid=2, UDP 14541) 160 m aralıkla 12,0 m irtifaya kaldırılmıştır. İHA-2 hafif yanal ofsetle "
           "9,0 m/s hızla İHA-1’e doğru yaklaşırken İHA-1, 12,0 m/s hız ve PN + Kamera IBVS güdümüyle 20,5 m/s kapanma hızına "
           "ulaşmıştır. İlk 1008 örnekte GNSS+PN ile rota hizalanmış, 67 m mesafeden itibaren macenta işaretçiye kilitlenilerek "
           "(843 örnek) 5,38 m güvenli minimum önleme mesafesinde görev tamamlanmıştır (son %30 ort. |err_u|: 0,002).",
           size=9.9, sa=3.5, ls=1.24)
    add_fig(doc, "fig_s4_grid.png", 15.8,
            "Şekil 3.5 Senaryo 4 (Yaklaşan İHA): (a) GNSS+PN orta menzil, (b) kamera kilidi (44,6 m, Vc=20,3 m/s) ve (c) terminal önleme (5,4 m).", sa=5)
    add_table_caption(doc, "Tablo 3.2 Tüm senaryoların karşılaştırmalı simülasyon test sonuçları (gerçek CSV kayıtları)", sb=4, sa=2.5)
    add_bw_table(doc, ["Senaryo", "Örnek (N)", "Süre (s)", "d_baş (m)", "d_min (m)", "Maks. Vc (m/s)", "Kamera Kilidi"], [
        ["s1 — Duba (EH Jamming)", "1279", "15,2", "139,6", "5,42", "12,4", "%100,0"],
        ["s2 — Bina (Standoff)", "1187", "14,1", "155,1", "11,91", "12,4", "%93,6"],
        ["s3a — 100 km/h (Pure Pursuit)", "2297", "15,7", "317,7", "74,71", "36,8", "%72,9"],
        ["s3b — 100 km/h (PN + Kamera)", "2018", "15,7", "317,8", "18,30", "32,4", "%61,9"],
        ["s4 — Yaklaşan İHA (Çift PX4)", "1851", "10,4", "159,6", "5,38", "20,5", "%45,5"],
    ], widths_cm=[4.7, 1.8, 1.6, 1.9, 1.9, 2.2, 1.9], font_size=8.2, pad_pt=2.5)

    # --- SAYFA 10: 3.5 TELEMETRI ANALIZI & HATA ISTATISTIKLERI ---
    add_sub_title(doc, "3.5 Telemetri Analizi, Faz İstatistikleri ve Hata Değerlendirmesi", sb=0, sa=2.5, size=12, pb=True)
    p_text(doc,
           "Beş koşum boyunca kontrol döngüsü hızında kaydedilen 8.632 telemetri örneği (medyan simülasyon adımı Δt ≈ 24–28 ms) "
           "ortak zaman ekseninde incelenmiştir. Statik hedeflerde (s1 ve s2) kapanma hızı 12,4 m/s civarında kararlı kalıp "
           "terminal fazda yumuşakça sönümlenmiş ve yatay piksel hatası sıfır civarına oturmuştur. Yüksek hızlı geçişlerde "
           "(s3b: 45,5°/s maks |λ̇|) aracın büyük yanal geçiş hızı ve İHA yatış açısı (roll/pitch) kamera LOS açısında geçici "
           "dalgalanmalar oluşturmuş; s4’te kafa kafaya yüksek kapanma hızına rağmen düşük |err_u| (0,002) korunmuştur.",
           size=9.8, sa=2.5, ls=1.22)
    add_fig(doc, "fig_telemetry_panel.png", 15.6,
            "Şekil 3.6 Dört senaryonun mesafe, kapanma hızı (Vc), kamera LOS açısı ve normalize piksel hatası (err_u) grafikleri.", sa=3)
    add_fig(doc, "fig_trajectories_overview.png", 15.8,
            "Şekil 3.7 Dört senaryonun ENU düzlemindeki kuşbakışı uçuş yörüngeleri ve hedef konumları.", sa=4)
    add_table_caption(doc, "Tablo 3.3 CSV kayıtlarından hesaplanan faz dağılımı ve piksel hatası istatistikleri", sb=2, sa=2)
    add_bw_table(doc, ["Senaryo", "Orta Menzil (N)", "Hibrit/Terminal (N)", "Ort. |err_u|", "Son %30 |err_u|", "Maks. |λ̇| (°/s)"], [
        ["s1 — Duba", "741 (GNSS)", "226 (Hibrit) / 312 (EH)", "0,008", "0,003", "1,9"],
        ["s2 — Bina", "777 (GNSS)", "410 (Hibrit)", "0,010", "0,007", "3,4"],
        ["s3a — Araç (PP)", "2297 (Baseline)", "—", "0,014", "0,015", "21,9"],
        ["s3b — Araç (PN)", "1363 (PN+Lead)", "655 (PN+Kamera)", "0,106", "0,057", "45,5"],
        ["s4 — Yaklaşan İHA", "1008 (PN+Coord)", "843 (PN+Kamera)", "0,002", "0,002", "7,0"],
    ], widths_cm=[2.8, 2.7, 3.8, 2.0, 2.3, 2.4], font_size=8.0, pad_pt=2.3)

    # --- SAYFA 11: 4 SONUC & KAYNAKCA ---
    add_major_title(doc, "4 SONUÇ", sb=0, sa=8, size=18, pb=True)
    p_text(doc,
           "Bu çalışmada, PX4 SITL ve Gazebo Harmonic ortamında dört bağımsız taktik hedef senaryosunu uzak menzilden "
           "(140–160 m) ele alan modüler bir koordinat ve kamera hibrit güdüm simülatörü geliştirilmiş ve doğrulanmıştır. "
           "Tüm senaryolar kendi izole Gazebo dünyalarında koşulmuş; 26 gerçek çift açılı (3. şahıs Gazebo + Ön Kamera HUD) "
           "ekran görüntüsü ve 8.632 satırlık CSV telemetri kaydıyla nicel olarak değerlendirilmiştir.",
           size=10.2, sa=5, ls=1.26)
    p_text(doc,
           "Elde edilen temel bulgular şunlardır: (1) Senaryo 1’de (duba) 24 m kala GNSS kesilerek simüle edilen Elektronik Harp "
           "(jamming) koşullarında pasif kamera IBVS güdümü %100,0 kilit oranı ve son %30 kilitli örnekte 0,003 piksel hatasıyla 5,42 m standoff "
           "yaklaşmayı başarmıştır. (2) Senaryo 2’de (bina) mavi cephe hedefine %93,6 kilit oranıyla 5,91 m duvar önü güvenli "
           "duruş sağlanmıştır. (3) Senaryo 3’te 100 km/h (27,78 m/s) araçta Saf Takip (74,71 m) hız açığı nedeniyle yetersiz "
           "kalırken PN + Lead-Intercept + Kamera minimum mesafeyi 18,30 m’ye indirerek 4,1 kat iyileşme sağlamıştır. "
           "(4) Senaryo 4’te çift PX4 kontrolü ile 20,5 m/s kapanma hızında 5,38 m güvenli önleme gerçekleştirilmiştir.",
           size=10.2, sa=5, ls=1.24)
    p_text(doc,
           "Gelecek çalışmalarda; renk tabanlı HSV algılamanın yerini YOLO/derin öğrenme tabanlı hedef tespitinin alması, "
           "yüksek yatış açılarında görüş hattını kararlı tutan aktif stabilize gimbal eklenmesi, Weibull + Dryden rüzgar/türbülans "
           "modellerinin entegrasyonu ve algoritmaların gerçek Pixhawk donanımıyla saha testlerinde doğrulanması hedeflenmektedir.",
           size=10.2, sa=8, ls=1.24)

    add_major_title(doc, "KAYNAKÇA", sb=4, sa=6, size=18)
    p_text(doc,
           "Web belgelerine erişim ve yerel simülasyon tarihi: Aralık 2026. Numaralı atıflar ilgili metin, tablo veya açıklamada kullanılmıştır.",
           size=9.2, align=WD_ALIGN_PARAGRAPH.LEFT, sb=0, sa=4.5, ls=1.14)
    for ref in [
        "[1] PX4 Autopilot User Guide, “Windows Development Environment (WSL2-Based) & Gazebo Harmonic Simulation,” Dronecode Foundation, 2026. https://docs.px4.io/main/en/dev_setup/dev_env_windows_wsl",
        "[2] Open Robotics, “Gazebo Harmonic (gz-sim8) Documentation and gz-transport13 API,” 2026. https://gazebosim.org/docs/harmonic",
        "[3] MAVLink Protocol Developer Guide, “Common Message Set: GLOBAL_POSITION_INT, ATTITUDE, SET_POSITION_TARGET_LOCAL_NED,” 2026. https://mavlink.io/en/messages/common.html",
        "[4] P. Zarchan, Tactical and Strategic Missile Guidance, 6th ed., Reston, VA: AIAA Progress in Astronautics and Aeronautics, 2012.",
        "[5] S. Hutchinson, G. D. Hager, and P. I. Corke, “A Tutorial on Visual Servo Control,” IEEE Transactions on Robotics and Automation, vol. 12, no. 5, pp. 651–670, 1996.",
        "[6] B. L. Stevens, F. L. Lewis, and E. N. Johnson, Aircraft Control and Simulation: Dynamics, Controls Design, and Autonomous Systems, 3rd ed., Hoboken, NJ: Wiley, 2015.",
        "[7] R. W. Beard and T. W. McLain, Small Unmanned Aircraft: Theory and Practice, Princeton, NJ: Princeton University Press, 2012.",
        "[8] N. A. Shneydor, Missile Guidance and Pursuit: Kinematics, Dynamics and Control, Chichester, UK: Horwood Publishing, 1998.",
        "[9] G. Bradski, “The OpenCV Library,” Dr. Dobb’s Journal of Software Tools, 2000. https://opencv.org",
        "[10] Microsoft Learn, “Install Linux on Windows with WSL and WSLg,” 2026. https://learn.microsoft.com/en-gb/windows/wsl/install",
    ]:
        p = p_text(doc, ref, size=9.1, align=WD_ALIGN_PARAGRAPH.LEFT, sb=0, sa=3.8, ls=1.14)
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)

    doc.save(OUT_DOCX)
    scrub_template_leftovers(OUT_DOCX)
    print(f"SAVED: {OUT_DOCX} ({os.path.getsize(OUT_DOCX)//1024} KB)")


if __name__ == "__main__":
    build()
