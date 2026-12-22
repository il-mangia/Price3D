use crate::model::*;
use image::{DynamicImage, ImageDecoder, ImageFormat, ImageReader};
use std::fmt::Write;
use std::io::Cursor;
pub const NOTICES: &str = include_str!("../../shared/avvertenze.txt");
fn decode_image(bytes: &[u8]) -> Result<DynamicImage, String> {
    let reader = ImageReader::new(Cursor::new(bytes))
        .with_guessed_format()
        .map_err(|e| e.to_string())?;
    let mut decoder = reader.into_decoder().map_err(|_| "Immagine non valida")?;
    if decoder.total_bytes() > 160_000_000 {
        return Err("Risoluzione troppo alta".into());
    }
    let orientation = decoder.orientation().ok();
    let mut img = DynamicImage::from_decoder(decoder).map_err(|_| "Immagine danneggiata")?;
    if let Some(o) = orientation {
        img.apply_orientation(o)
    }
    Ok(img)
}
impl Photo {
    pub fn new(bytes: &[u8]) -> Result<Self, String> {
        let mut img = decode_image(bytes)?;
        if img.width().max(img.height()) > 1600 {
            img = img.thumbnail(1600, 1600)
        }
        let mut buf = Cursor::new(Vec::new());
        img.to_rgba8()
            .write_to(&mut buf, ImageFormat::Png)
            .map_err(|e| e.to_string())?;
        Ok(Self {
            png: buf.into_inner(),
            #[cfg(feature = "desktop-ui")]
            texture: None,
        })
    }
    #[cfg(feature = "desktop-ui")]
    pub fn show(&mut self, ui: &mut eframe::egui::Ui) {
        use eframe::egui::*;
        if self.texture.is_none() {
            if let Ok(img) = decode_image(&self.png) {
                let thumb = img.thumbnail(220, 140).to_rgba8();
                let color = ColorImage::from_rgba_unmultiplied(
                    [thumb.width() as usize, thumb.height() as usize],
                    &thumb,
                );
                self.texture = Some(ui.ctx().load_texture("foto", color, TextureOptions::LINEAR));
            }
        }
        if let Some(t) = &self.texture {
            ui.image((t.id(), t.size_vec2() * 0.5));
        }
    }
}
fn base64(data: &[u8]) -> String {
    const TABLE: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::with_capacity(data.len().div_ceil(3) * 4);
    for block in data.chunks(3) {
        let mut b = [0; 4];
        b[1..=block.len()].copy_from_slice(block);
        let n = u32::from_be_bytes(b);
        for i in 0..4 {
            out.push(if i > block.len() {
                '='
            } else {
                TABLE[((n >> (18 - 6 * i)) & 63) as usize] as char
            });
        }
    }
    out
}
fn escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
}
const BAD: &str = "Progetto non valido o incompleto";
impl Doc {
    // UTF-8 header with counted rows followed by the self-contained PNG.
    pub fn encode(&self) -> Vec<u8> {
        let mut s = format!("Price3D/3\n{}\n{}\n", self.prints.len(), self.extras.len());
        for field in self
            .info
            .iter()
            .chain(&self.settings)
            .chain(self.prints.iter().flatten())
            .chain(self.extras.iter().flatten())
        {
            writeln!(s, "{}", field.replace(['\r', '\n'], " ")).unwrap();
        }
        let mut data = s.into_bytes();
        if let Some(p) = &self.photo {
            data.extend_from_slice(&p.png)
        }
        data
    }
    pub fn decode(mut data: &[u8]) -> Result<Self, String> {
        fn line(data: &mut &[u8]) -> Result<String, String> {
            let i = data.iter().position(|v| *v == 10).ok_or(BAD)?;
            let s = std::str::from_utf8(&data[..i])
                .map_err(|_| BAD)?
                .trim_end_matches('\r')
                .to_string();
            *data = &data[i + 1..];
            Ok(s)
        }
        fn row<const N: usize>(data: &mut &[u8]) -> Result<[String; N], String> {
            let mut a = std::array::from_fn(|_| String::new());
            for v in &mut a {
                *v = line(data)?
            }
            Ok(a)
        }
        let version = line(&mut data)?;
        if version == "Price3D/2" {
            return Self::legacy(data);
        }
        if version != "Price3D/3" {
            return Err(BAD.into());
        }
        let n = line(&mut data)?.parse::<usize>().map_err(|_| BAD)?;
        let m = line(&mut data)?.parse::<usize>().map_err(|_| BAD)?;
        if !(1..=1000).contains(&n) || m > 1000 {
            return Err(BAD.into());
        }
        let mut d = Self {
            info: row(&mut data)?,
            settings: row(&mut data)?,
            prints: (0..n).map(|_| row(&mut data)).collect::<Result<_, _>>()?,
            extras: (0..m).map(|_| row(&mut data)).collect::<Result<_, _>>()?,
            photo: None,
        };
        d.quote()?;
        if !data.is_empty() {
            d.photo = Some(Photo::new(data)?)
        }
        Ok(d)
    }
    fn legacy(data: &[u8]) -> Result<Self, String> {
        let mut lines = std::str::from_utf8(data).map_err(|_| BAD)?.lines();
        let mut d = Doc::default();
        d.info[0] = lines.next().ok_or(BAD)?.into();
        d.info[1] = lines.next().ok_or(BAD)?.into();
        let f = lines
            .map(|s| s.trim().replace(',', ".").parse::<f64>().map_err(|_| BAD))
            .collect::<Result<Vec<_>, _>>()?;
        if f.len() != 27 {
            return Err(BAD.into());
        }
        let n = f[0];
        d.settings = [
            f[10],
            f[9] / 1000.,
            f[11],
            f[12],
            f[13] + f[14],
            f[7] + f[8],
            f[19],
            (f[17] + n * f[18]) / 60.,
            f[23],
            0.,
        ]
        .map(|v| v.to_string());
        d.prints[0] = [
            d.info[0].clone(),
            String::new(),
            f[4].to_string(),
            f[3].to_string(),
            (f[1] + f[2] / 60.).to_string(),
            n.to_string(),
        ];
        if f[5] > 0. {
            d.prints.push([
                "Supporti".into(),
                String::new(),
                f[6].to_string(),
                f[5].to_string(),
                "0".into(),
                n.to_string(),
            ])
        }
        for (label, value) in [
            ("Progettazione", f[15] * f[16] / 60.),
            ("Componenti e consegna", n * f[20] + f[21] + f[22]),
        ] {
            if value > 0. {
                d.extras.push([label.into(), "1".into(), value.to_string()]);
            }
        }
        let discount = d.quote()?.sale * f[24] / 100.;
        d.settings[9] = discount.to_string();
        d.quote()?;
        Ok(d)
    }
    #[cfg(any(test, not(feature = "desktop-ui")))]
    pub fn export(&self, q: &Quote) -> String {
        self.html(q, None)
    }
    pub fn html(&self, q: &Quote, company: Option<&Photo>) -> String {
        let logo=company.map(|p|format!(r#"<img alt="Logo aziendale" style="margin:0 0 15px;max-width:180px;max-height:80px;border-radius:0" src="data:image/png;base64,{}">"#,base64(&p.png))).unwrap_or_default();
        let footer = NOTICES
            .lines()
            .map(|s| format!("<p>{}</p>", escape(s)))
            .collect::<String>();
        let [title, client, issuer, contacts, date, id, notes] =
            self.info.each_ref().map(|s| escape(s));
        let photo = self
            .photo
            .as_ref()
            .map(|p| {
                format!(
                    "<img alt=\"Immagine del progetto\" src=\"data:image/png;base64,{}\">",
                    base64(&p.png)
                )
            })
            .unwrap_or_default();
        let mut rows = String::new();
        for [name, mat, _, _, _, qty] in &self.prints {
            let label = if name.is_empty() {
                &title
            } else {
                &escape(name)
            };
            write!(
                rows,
                "<tr><td>{label}</td><td>{}</td><td>{}</td></tr>",
                escape(mat),
                escape(qty)
            )
            .unwrap();
        }
        for [name, qty, _] in &self.extras {
            if qty
                .trim()
                .replace(',', ".")
                .parse::<f64>()
                .unwrap_or_default()
                > 0.
            {
                write!(
                    rows,
                    "<tr><td>{}</td><td>Accessorio</td><td>{}</td></tr>",
                    escape(name),
                    escape(qty)
                )
                .unwrap();
            }
        }
        let discount = if q.discount > 0. {
            format!(
                "<p>Prezzo di vendita <b>{}</b></p><p>Sconto <b>− {}</b></p>",
                money(q.sale),
                money(q.discount)
            )
        } else {
            String::new()
        };
        format!(
            r#"<!doctype html><html lang="it"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Preventivo {id} • {title}</title>
<style>body{{margin:5% auto;width:90%;max-width:760px;font:16px/1.5 'Segoe UI',sans-serif;color:#10273d;overflow-wrap:anywhere}}header{{border-top:6px solid #0085a4;padding-top:16px;color:#007690;letter-spacing:1px}}b{{float:right}}h2{{color:#007690}}img{{display:block;max-width:100%;max-height:270px;margin:18px auto;border-radius:12px}}table{{border-collapse:collapse;width:100%;text-align:left}}td,th{{padding:10px;border-bottom:1px solid #dae3ef}}td:last-child,th:last-child{{text-align:right}}small{{color:#526a80}}section,tr{{break-inside:avoid}}@media print{{body{{width:100%;margin:0}}}}</style>
<header>{logo}PREVENTIVO {id} <b>{date}</b></header><p>{issuer} &nbsp; {contacts}</p><h1>{title}</h1><p>{client}</p>{photo}
<table><thead><tr><th>Descrizione</th><th>Materiale / tipo</th><th>Qtà</th></tr></thead><tbody>{rows}</tbody></table>
<section>{discount}<h2>Totale da pagare <b>{}</b></h2><p>{notes}</p><small>Preventivo non fiscale. Importi in euro.</small></section><footer style="break-inside:avoid;border-top:1px solid #dae3ef;margin-top:24px;color:#42596a;font-size:13px">{footer}</footer></html>"#,
            money(q.total)
        )
    }
}
#[test]
fn portable() {
    let mut d = Doc::default();
    d.info[1] = "<script>".into();
    d.photo = Some(Photo::new(include_bytes!("../assets/Logo.png")).unwrap());
    let copy = Doc::decode(&d.encode()).unwrap();
    let html = copy.export(&copy.quote().unwrap());
    assert!(html.contains("data:image/png;base64,iVBOR"));
    assert!(html.contains("&lt;script&gt;"));
    assert!(!html.contains("<script>"));
    assert_eq!(base64(b"abcde"), "YWJjZGU=");
    assert_eq!(base64(b"a"), "YQ==");
}
#[test]
fn previous_project() {
    let data=b"Price3D/2\nModello\nCliente\n1\n3\n30\n85\n22\n0\n22\n5\n3\n120\n0.25\n500\n5000\n0.04\n0\n0\n30\n10\n5\n20\n0\n1\n0\n40\n0\n0\n22";
    let doc = Doc::decode(data).unwrap();
    assert_eq!(doc.quote().unwrap().time, 3.5);
    assert!(!doc.export(&doc.quote().unwrap()).contains("<img"));
}
#[test]
fn image_formats() {
    for format in [ImageFormat::Jpeg, ImageFormat::Png, ImageFormat::WebP] {
        let mut file = Cursor::new(Vec::new());
        DynamicImage::new_rgb8(48, 32)
            .write_to(&mut file, format)
            .unwrap();
        let p = Photo::new(file.get_ref()).unwrap();
        let img = decode_image(&p.png).unwrap();
        assert_eq!((img.width(), img.height()), (48, 32));
    }
    assert!(Photo::new(b"bad image").is_err());
}
