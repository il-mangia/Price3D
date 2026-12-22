use crate::{document::NOTICES, model::*};
use std::{collections::BTreeMap, fmt::Write as _, io::Write as _};
use ttf_parser::Face;

#[derive(Default)]
struct File(Vec<Vec<u8>>);
impl File {
    fn add(&mut self, data: impl Into<Vec<u8>>) -> usize {
        self.0.push(data.into());
        self.0.len()
    }
    fn stream(&mut self, attr: &str, bytes: &[u8]) -> usize {
        let mut z = flate2::write::ZlibEncoder::new(Vec::new(), flate2::Compression::fast());
        z.write_all(bytes).unwrap();
        let data = z.finish().unwrap();
        let mut obj = format!(
            "<<{attr} /Filter /FlateDecode /Length {}>>\nstream\n",
            data.len()
        )
        .into_bytes();
        obj.extend(data);
        obj.extend(b"\nendstream");
        self.add(obj)
    }
    fn image(&mut self, p: &Photo) -> Result<(usize, f32, f32), String> {
        let mut img = image::load_from_memory(&p.png)
            .map_err(|e| e.to_string())?
            .to_rgba8();
        for pixel in img.pixels_mut() {
            let a = pixel[3] as u16;
            for i in 0..3 {
                pixel[i] = 255 - (((255 - pixel[i] as u16) * a + 127) / 255) as u8;
            }
        }
        let rgb = image::DynamicImage::ImageRgba8(img).into_rgb8();
        let (w, h) = rgb.dimensions();
        Ok((self.stream(&format!("/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB /BitsPerComponent 8"),&rgb),w as f32,h as f32))
    }
    fn finish(self) -> Vec<u8> {
        let mut out = b"%PDF-1.7\n%\xE2\xE3\xCF\xD3\n".to_vec();
        let n = self.0.len() + 1;
        let mut xref = format!("xref\n0 {n}\n0000000000 65535 f \n");
        for (i, obj) in self.0.into_iter().enumerate() {
            writeln!(xref, "{:010} 00000 n ", out.len()).unwrap();
            writeln!(out, "{} 0 obj", i + 1).unwrap();
            out.extend(obj);
            out.extend(b"\nendobj\n");
        }
        let at = out.len();
        writeln!(
            out,
            "{xref}trailer\n<< /Size {n} /Root 1 0 R >>\nstartxref\n{at}\n%%EOF"
        )
        .unwrap();
        out
    }
}
const INK: &str = "0.07 0.16 0.24";
const TEAL: &str = "0.0 0.39 0.42";
const DIM: &str = "0.25 0.34 0.41";
const PALE: &str = "0.92 0.96 0.96";

struct Layout<'a> {
    face: Face<'a>,
    glyphs: BTreeMap<u16, char>,
    pages: Vec<String>,
    y: i32,
    logo: Option<(usize, f32, f32)>,
}
impl Layout<'_> {
    fn op(&mut self, s: String) {
        self.pages.last_mut().unwrap().push_str(&s);
    }
    fn glyph(&self, c: char) -> ttf_parser::GlyphId {
        self.face
            .glyph_index(c)
            .or_else(|| self.face.glyph_index('?'))
            .unwrap()
    }
    fn width(&self, id: ttf_parser::GlyphId) -> i32 {
        (self.face.glyph_hor_advance(id).unwrap_or(0) as f32 * 1000.
            / self.face.units_per_em() as f32)
            .round() as i32
    }
    fn measure(&self, s: &str, size: i32) -> i32 {
        s.chars()
            .map(|c| self.width(self.glyph(c)) * size)
            .sum::<i32>()
            / 1000
    }
    fn lines(&self, s: &str, size: i32, max: i32) -> Vec<String> {
        let mut result = Vec::new();
        let mut line = String::new();
        let mut width = 0;
        for word in s.split_whitespace() {
            let space = self.width(self.glyph(' ')) * size;
            if !line.is_empty()
                && (word.len() > 2048
                    || width + space + self.measure(word, size) * 1000 > max * 1000)
            {
                result.push(std::mem::take(&mut line));
                width = 0;
            }
            if !line.is_empty() {
                line.push(' ');
                width += space;
            }
            for c in word.chars() {
                let w = self.width(self.glyph(c)) * size;
                if width + w > max * 1000 {
                    result.push(std::mem::take(&mut line));
                    width = 0;
                }
                line.push(c);
                width += w;
            }
        }
        if !line.is_empty() {
            result.push(line);
        }
        result
    }
    fn text(&mut self, x: i32, y: i32, size: i32, color: &str, s: &str) {
        let mut hex = String::new();
        for c in s.chars() {
            let g = self.glyph(c).0;
            self.glyphs.entry(g).or_insert(c);
            write!(hex, "{g:04X}").unwrap();
        }
        self.op(format!(
            "BT {color} rg /F {size} Tf {x} {} Td <{hex}> Tj ET\n",
            842 - y
        ));
    }
    fn right(&mut self, y: i32, size: i32, color: &str, s: &str) {
        self.text(551 - self.measure(s, size), y, size, color, s)
    }
    fn rect(&mut self, top: i32, h: i32, color: &str) {
        self.op(format!("{color} rg 44 {} 507 {h} re f\n", 842 - top - h))
    }
    fn picture(
        &mut self,
        (_, w, h): (usize, f32, f32),
        key: &str,
        x: i32,
        top: i32,
        mw: f32,
        mh: f32,
    ) {
        let scale = (mw / w).min(mh / h);
        let (w, h) = (scale * w, scale * h);
        self.op(format!(
            "q {w:.3} 0 0 {h:.3} {x} {:.3} cm /{key} Do Q\n",
            842. - top as f32 - h
        ));
    }
    fn page(&mut self) {
        self.pages.push(String::new());
        self.rect(32, 3, TEAL);
        if let Some(img) = self.logo {
            self.picture(img, "Logo", 44, 46, 160., 48.);
        }
        self.right(72, 21, TEAL, "PREVENTIVO");
        self.rect(790, 1, PALE);
        self.text(44, 807, 9, DIM, "Preventivo non fiscale. Importi in euro.");
        self.right(807, 9, DIM, &format!("Pagina {}", self.pages.len()));
        self.y = 110;
    }
    fn room(&mut self, h: i32) {
        if self.y + h > 780 {
            self.page();
        }
    }
    fn paragraph(&mut self, s: &str, size: i32, color: &str) {
        for line in self.lines(s, size, 505) {
            self.room(size + 5);
            self.text(44, self.y + size, size, color, &line);
            self.y += size + 5;
        }
    }
    fn table(&mut self) {
        self.room(52);
        self.rect(self.y, 25, TEAL);
        for (x, name) in [
            (53, "Descrizione"),
            (326, "Materiale / tipo"),
            (485, "Quantità"),
        ] {
            self.text(x, self.y + 17, 11, "1 1 1", name);
        }
        self.y += 25;
    }
    fn row(&mut self, a: &str, b: &str, c: &str) {
        let cols = [
            self.lines(a, 11, 260),
            self.lines(b, 11, 146),
            self.lines(c, 11, 57),
        ];
        let count = cols.iter().map(Vec::len).max().unwrap().max(1);
        for i in 0..count {
            if self.y + 26 > 780 {
                self.page();
                self.table();
            }
            for (x, col) in [53, 326, 485].into_iter().zip(&cols) {
                if let Some(s) = col.get(i) {
                    self.text(x, self.y + 17, 11, INK, s);
                }
            }
            self.y += 16;
        }
        self.y += 9;
        self.rect(self.y, 1, PALE);
    }
    fn font(&self, file: &mut File, bytes: &[u8]) -> usize {
        let data = file.stream(&format!("/Length1 {}", bytes.len()), bytes);
        let desc=file.add(format!("<< /Type /FontDescriptor /FontName /Ubuntu-Light /Flags 32 /FontBBox [-500 -400 2000 1200] /ItalicAngle 0 /Ascent 932 /Descent -250 /CapHeight 700 /StemV 70 /FontFile2 {data} 0 R >>"));
        let mut widths = String::new();
        let mut map=String::from("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n/CMapName /PriceUnicode def\n/CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n");
        for chunk in self.glyphs.iter().collect::<Vec<_>>().chunks(100) {
            writeln!(map, "{} beginbfchar", chunk.len()).unwrap();
            for &(g, c) in chunk {
                write!(widths, "{g} [{}] ", self.width(ttf_parser::GlyphId(*g))).unwrap();
                let mut utf = [0; 2];
                let mut code = String::new();
                for u in c.encode_utf16(&mut utf) {
                    write!(code, "{u:04X}").unwrap();
                }
                writeln!(map, "<{g:04X}> <{code}>").unwrap();
            }
            map.push_str("endbfchar\n");
        }
        map.push_str("endcmap\nCMapName currentdict /CMap defineresource pop\nend end");
        let unicode = file.stream("", map.as_bytes());
        let cid=file.add(format!("<< /Type /Font /Subtype /CIDFontType2 /BaseFont /Ubuntu-Light /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor {desc} 0 R /CIDToGIDMap /Identity /W [{widths}] >>"));
        file.add(format!("<< /Type /Font /Subtype /Type0 /BaseFont /Ubuntu-Light /Encoding /Identity-H /DescendantFonts [{cid} 0 R] /ToUnicode {unicode} 0 R >>"))
    }
}

pub fn export(d: &Doc, q: &Quote, logo: Option<&Photo>) -> Result<Vec<u8>, String> {
    let fonts = eframe::egui::FontDefinitions::default();
    let bytes = &fonts.font_data["Ubuntu-Light"].font;
    let face = Face::parse(bytes, 0).map_err(|_| "Carattere per PDF non disponibile")?;
    let mut file = File::default();
    file.add("<< /Type /Catalog /Pages 2 0 R >>");
    file.add("");
    let logo = logo.map(|p| file.image(p)).transpose()?;
    let photo = d.photo.as_ref().map(|p| file.image(p)).transpose()?;
    let mut l = Layout {
        face,
        glyphs: BTreeMap::new(),
        pages: vec![],
        y: 0,
        logo,
    };
    l.page();
    let [title, client, issuer, contacts, date, id, notes] = &d.info;
    let meta = [id, date]
        .into_iter()
        .filter(|s| !s.is_empty())
        .map(String::as_str)
        .collect::<Vec<_>>()
        .join("   /   ");
    l.paragraph(&meta, 11, TEAL);
    l.paragraph(issuer, 13, INK);
    l.paragraph(contacts, 10, DIM);
    l.y += 12;
    l.paragraph(title, 22, INK);
    if !client.is_empty() {
        l.paragraph(&format!("Cliente · {client}"), 12, DIM);
    }
    l.y += 14;
    if let Some(img) = photo {
        l.room(196);
        l.picture(img, "Foto", 44, l.y, 507., 130.);
        l.y += 144;
    }
    l.table();
    for [name, mat, _, _, _, qty] in &d.prints {
        l.row(if name.is_empty() { title } else { name }, mat, qty);
    }
    for [name, qty, _] in &d.extras {
        if qty
            .trim()
            .replace(',', ".")
            .parse::<f64>()
            .unwrap_or_default()
            > 0.
        {
            l.row(name, "Accessorio", qty);
        }
    }
    let height = NOTICES
        .lines()
        .map(|s| l.lines(s, 10, 505).len() as i32 * 15 + 5)
        .sum::<i32>();
    let totals = if q.discount > 0. { 100 } else { 62 };
    l.room(totals + height + 24 + 16 * l.lines(notes, 11, 505).len().min(10) as i32);
    l.y += 14;
    if q.discount > 0. {
        for (label, v) in [("Prezzo di vendita", q.sale), ("Sconto", -q.discount)] {
            l.text(44, l.y + 12, 11, DIM, label);
            l.right(l.y + 12, 11, INK, &money(v));
            l.y += 19;
        }
    }
    l.rect(l.y, 36, PALE);
    l.text(53, l.y + 24, 15, TEAL, "Totale da pagare");
    let amount = money(q.total);
    l.text(541 - l.measure(&amount, 17), l.y + 24, 17, TEAL, &amount);
    l.y += 48;
    l.paragraph(notes, 11, INK);
    l.room(height + 24);
    l.y = 780 - height;
    l.rect(l.y - 10, 1, TEAL);
    for line in NOTICES.lines() {
        l.paragraph(line, 10, DIM);
        l.y += 5;
    }
    let font = l.font(&mut file, bytes);
    let mut images = String::new();
    for (name, img) in [("Logo", logo), ("Foto", photo)] {
        if let Some((id, _, _)) = img {
            write!(images, "/{name} {id} 0 R ").unwrap();
        }
    }
    let count = l.pages.len();
    let mut kids = String::new();
    for page in l.pages {
        let contents = file.stream("", page.as_bytes());
        let index=file.add(format!("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F {font} 0 R >> /XObject << {images} >> >> /Contents {contents} 0 R >>"));
        write!(kids, "{index} 0 R ").unwrap();
    }
    file.0[1] = format!("<< /Type /Pages /Count {count} /Kids [{kids}] >>").into_bytes();
    Ok(file.finish())
}

#[test]
fn quote_files() {
    let mut d = Doc::default();
    d.info = [
        "Supporto da tavolo",
        "Mario Rossi",
        "Laboratorio 3D",
        "info@example.org",
        "22/12/2026",
        "P-026",
        "Pagamento alla consegna",
    ]
    .map(String::from);
    d.prints[0] = ["Supporto", "PLA · Verde", "20", "55", "2", "1"].map(String::from);
    d.settings[7] = "0,1".into();
    d.settings[9] = "0,25".into();
    let logo = Photo::new(include_bytes!("../assets/Logo.png")).unwrap();
    let q = d.quote().unwrap();
    let html = d.html(&q, Some(&logo));
    assert!(html.contains("Logo aziendale"));
    for s in NOTICES.lines() {
        assert_eq!(html.matches(s).count(), 1);
    }
    for mode in ["base", "foto", "lungo"] {
        if mode == "foto" {
            d.photo = Some(Photo::new(&logo.png).unwrap());
        }
        if mode == "lungo" {
            d.prints.resize(65, d.prints[0].clone());
            d.prints[5][0] = "abc".repeat(90);
        }
        let pdf = export(&d, &d.quote().unwrap(), Some(&logo)).unwrap();
        assert!(pdf.starts_with(b"%PDF-1.7"));
        if let Some(dir) = std::env::var_os("PRICE3D_PREVIEW") {
            std::fs::write(
                std::path::PathBuf::from(dir).join(format!("{mode}.pdf")),
                pdf,
            )
            .unwrap();
        }
    }
}
