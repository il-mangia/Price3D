#![windows_subsystem = "windows"]
mod model;
use eframe::egui::*;
use model::*;
use std::fs;

const NAVY: Color32 = Color32::from_rgb(12, 35, 59);
const BLUE: Color32 = Color32::from_rgb(0, 115, 148);
const SUB: Color32 = Color32::from_rgb(81, 103, 127);
const BG: Color32 = Color32::from_rgb(239, 244, 249);
const WHITE: Color32 = Color32::WHITE;
const ICE: Color32 = Color32::from_rgb(182, 207, 225);
const CYAN: Color32 = Color32::from_rgb(73, 224, 225);
const COLORS: [Color32; 6] = [
    CYAN,
    Color32::from_rgb(255, 199, 97),
    Color32::from_rgb(109, 166, 255),
    Color32::from_rgb(255, 139, 123),
    Color32::from_rgb(177, 149, 255),
    Color32::from_rgb(126, 222, 163),
];

fn main() -> eframe::Result<()> {
    let icon = eframe::icon_data::from_png_bytes(include_bytes!("../assets/Logo.png")).unwrap();
    let img =
        ColorImage::from_rgba_unmultiplied([icon.width as usize, icon.height as usize], &icon.rgba);
    let options = eframe::NativeOptions {
        viewport: ViewportBuilder::default()
            .with_icon(icon)
            .with_inner_size([1120., 800.])
            .with_min_inner_size([950., 630.]),
        ..Default::default()
    };
    eframe::run_native(
        "Price3D  •  Preventivi di stampa",
        options,
        Box::new(move |cc| {
            let ctx = &cc.egui_ctx;
            ctx.set_visuals(Visuals::light());
            ctx.style_mut(|s| {
                s.visuals.override_text_color = Some(NAVY);
                s.visuals.extreme_bg_color = BG;
                s.visuals.widgets.inactive.bg_stroke =
                    Stroke::new(1_f32, Color32::from_rgb(216, 226, 235));
                s.visuals.selection.bg_fill = Color32::from_rgb(154, 225, 237);
                s.spacing.item_spacing = vec2(10., 7.);
                s.spacing.button_padding = vec2(14., 8.);
                s.text_styles
                    .insert(TextStyle::Body, FontId::proportional(15.));
                s.text_styles
                    .insert(TextStyle::Button, FontId::proportional(15.));
            });
            Ok(Box::new(App {
                logo: ctx.load_texture("Price3D", img, TextureOptions::LINEAR),
                doc: Doc::default(),
                tab: 0,
                status: String::new(),
                pending: None,
            }))
        }),
    )
}
struct Doc {
    name: String,
    client: String,
    raw: Vec<String>,
}
impl Default for Doc {
    fn default() -> Self {
        Self {
            name: "Stampa personalizzata".into(),
            client: String::new(),
            raw: FIELDS.iter().map(|f| f.2.into()).collect(),
        }
    }
}
fn money(v: f64) -> String {
    format!("{v:.2} €").replace('.', ",")
}
fn escape(s: &str) -> String {
    s.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
}
impl Doc {
    fn encode(&self) -> String {
        format!(
            "Price3D/2\n{}\n{}\n{}",
            self.name,
            self.client,
            self.raw.join("\n")
        )
    }
    fn decode(s: &str) -> Result<Self, String> {
        let mut lines = s.lines();
        if lines.next() != Some("Price3D/2") {
            return Err("File Price3D non riconosciuto".into());
        }
        let name = lines.next().unwrap_or_default().into();
        let client = lines.next().unwrap_or_default().into();
        let raw: Vec<String> = lines.map(String::from).collect();
        parse(&raw)?;
        Ok(Self { name, client, raw })
    }
    fn export(&self, x: Inputs, q: &Quote) -> String {
        format!(
            r#"<!doctype html><html lang="it"><meta charset="utf-8"><title>Preventivo • Price3D</title>
<style>body{{margin:8% auto;width:80%;max-width:760px;font:18px/1.6 'Segoe UI',sans-serif;color:#10273d}}header{{border-top:6px solid #0085a4;padding-top:20px;color:#007690;letter-spacing:2px}}p{{border-bottom:1px solid #dae3ef;padding:12px 0}}b{{float:right}}h2{{color:#007690}}small{{color:#526a80}}</style>
<header>PRICE3D &nbsp; / &nbsp; PREVENTIVO DI STAMPA</header><h1>{}</h1><div>{}</div>
<p>Quantità <b>{} pz</b></p><p>Prezzo medio per pezzo, IVA inclusa <b>{}</b></p>
<p>Imponibile <b>{}</b></p><p>IVA {}% <b>{}</b></p><h2>Totale <b>{}</b></h2>
<small>Importi in euro. Eventuali sconti e spese di consegna sono inclusi nel totale.</small></html>"#,
            escape(&self.name),
            escape(&self.client),
            x.qty,
            money(q.total / x.qty),
            money(q.net),
            x.vat.to_string().replace('.', ","),
            money(q.tax),
            money(q.total)
        )
    }
}
struct App {
    logo: TextureHandle,
    doc: Doc,
    tab: usize,
    status: String,
    pending: Option<Doc>,
}
fn card(fill: Color32) -> Frame {
    Frame::none().fill(fill).rounding(16.).inner_margin(22.)
}
fn txt(s: impl Into<String>, size: f32, c: Color32) -> RichText {
    RichText::new(s).size(size).color(c)
}
fn button(ui: &mut Ui, label: &str, active: bool) -> bool {
    ui.add(
        Button::new(txt(label, 14., if active { WHITE } else { NAVY }))
            .fill(if active { BLUE } else { BG })
            .rounding(8.)
            .stroke(Stroke::NONE),
    )
    .clicked()
}
fn line(ui: &mut Ui, label: &str, value: String, color: Option<Color32>) {
    ui.horizontal(|ui| {
        if let Some(c) = color {
            let (r, _) = ui.allocate_exact_size(vec2(9., 9.), Sense::hover());
            ui.painter().circle_filled(r.center(), 4.5, c);
        }
        ui.label(txt(label, 14., ICE));
        ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
            ui.label(txt(value, 15., WHITE));
        });
    });
}
fn field(ui: &mut Ui, name: &str, unit: &str, v: &mut String, width: f32, hint: &str) -> bool {
    let mut changed = false;
    ui.allocate_ui_with_layout(vec2(width, 60.), Layout::top_down(Align::Min), |ui| {
        ui.spacing_mut().item_spacing.y = 4.;
        ui.label(txt(name, 14., SUB));
        Frame::none()
            .fill(BG)
            .rounding(7.)
            .inner_margin(Margin::symmetric(10., 8.))
            .show(ui, |ui| {
                ui.set_width(width - 20.);
                ui.horizontal(|ui| {
                    changed = ui
                        .add(
                            TextEdit::singleline(v)
                                .hint_text(hint)
                                .font(FontId::proportional(16.))
                                .frame(false)
                                .desired_width(width - if unit.is_empty() { 24. } else { 90. }),
                        )
                        .changed();
                    if !unit.is_empty() {
                        ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                            ui.label(txt(unit, 14., SUB));
                        });
                    }
                });
            });
    });
    changed
}
fn save(data: String, ext: &str) -> String {
    let Some(path) = rfd::FileDialog::new()
        .add_filter(ext, &[ext])
        .set_file_name(format!("Preventivo.{ext}"))
        .save_file()
    else {
        return String::new();
    };
    match fs::write(&path, data) {
        Ok(_) => format!("Salvato · {}", path.display()),
        Err(e) => e.to_string(),
    }
}
impl App {
    fn form(&mut self, ui: &mut Ui) {
        let w = ui.available_width() - 44.;
        let col = (w - 10.) / 2.;
        card(WHITE).show(ui, |ui| {
            ui.set_width(w);
            ui.label(txt("Dettagli del preventivo", 21., NAVY).strong());
            ui.horizontal(|ui| {
                if field(
                    ui,
                    "Progetto",
                    "",
                    &mut self.doc.name,
                    col,
                    "Nome del progetto",
                ) | field(ui, "Cliente", "", &mut self.doc.client, col, "Facoltativo")
                {
                    self.status.clear();
                }
            });
        });
        ui.add_space(6.);
        card(WHITE).show(ui,|ui|{
ui.set_width(w);
ui.horizontal(|ui|{
for (i,g) in GROUPS.iter().enumerate(){if button(ui,g,self.tab==i){self.tab=i;}}
});
ui.add_space(7.);
ui.label(txt(["Dati per singolo pezzo","Costi della stampante","Tempi e costi accessori","Prezzo al cliente"][self.tab],20.,NAVY).strong());
ui.label(txt(["Se stampi in serie, dividi tempo e peso del piatto per i pezzi ottenuti.","Usa il consumo medio misurato durante la stampa.","Preparazione, progetto e logistica si applicano una volta per ordine.","Il ricarico si applica al costo. Lo sconto riduce il guadagno."][self.tab],14.,SUB));
ui.add_space(4.);
let fields=FIELDS.iter().enumerate().filter(|(_,f)|f.3==self.tab).collect::<Vec<_>>();
for pair in fields.chunks(2){ui.horizontal(|ui|{
for &(i,f) in pair{if field(ui,f.0,f.1,&mut self.doc.raw[i],col,"0"){self.status.clear();}}
});}
ui.add_space(4.);
ui.label(txt(["Includi i supporti una volta sola. Le ristampe incidono su materiale, energia e macchina.","Ammortamento orario = prezzo di acquisto diviso per la vita utile.","La tariffa operatore copre preparazione e finitura.","La commissione è recuperata nel prezzo prima dell’IVA."][self.tab],13.,SUB));
});
    }
    fn summary(&mut self, ui: &mut Ui) {
        let w = ui.available_width() - 44.;
        card(NAVY).show(ui, |ui| {
            ui.set_width(w);
            ui.spacing_mut().item_spacing.y = 9.;
            ui.label(txt("TOTALE PREVENTIVO", 13., CYAN).strong());
            let x = match parse(&self.doc.raw) {
                Ok(x) => x,
                Err(e) => {
                    ui.label(txt(e, 16., WHITE));
                    return;
                }
            };
            let q = x.quote();
            ui.label(txt(money(q.total), 41., WHITE).strong());
            ui.label(txt(
                format!("{} pz   •   {} / pz", x.qty, money(q.total / x.qty)),
                16.,
                ICE,
            ));
            ui.add_space(5.);
            let (rect, _) = ui.allocate_exact_size(vec2(w, 9.), Sense::hover());
            let mut left = rect.left();
            for (c, v) in COLORS.iter().zip(q.costs) {
                if v > 0. {
                    let width = w * (v / q.cost) as f32;
                    ui.painter().rect_filled(
                        Rect::from_min_size(pos2(left, rect.top()), vec2(width, 9.)),
                        1.,
                        *c,
                    );
                    left += width;
                }
            }
            ui.add_space(4.);
            for i in 0..6 {
                line(ui, LABELS[i], money(q.costs[i]), Some(COLORS[i]));
            }
            ui.separator();
            line(ui, "Costo complessivo", money(q.cost), None);
            line(ui, "Commissioni", money(q.fees), None);
            line(ui, "Imponibile", money(q.net), None);
            line(ui, "IVA", money(q.tax), None);
            ui.separator();
            ui.horizontal(|ui| {
                ui.label(txt("Guadagno stimato", 16., WHITE));
                ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                    ui.label(
                        txt(
                            money(q.gain),
                            20.,
                            if q.gain < -0.005 { COLORS[3] } else { CYAN },
                        )
                        .strong(),
                    );
                });
            });
            let mins = (q.time * 60.).round() as u64;
            ui.label(txt(
                format!(
                    "{} h {:02} min   /   {:.1} g   •   senza ristampe",
                    mins / 60,
                    mins % 60,
                    q.weight
                )
                .replace('.', ","),
                13.,
                ICE,
            ));
            ui.add_space(7.);
            if ui
                .add_sized(
                    [w, 43.],
                    Button::new(txt("Esporta preventivo", 16., NAVY).strong())
                        .fill(CYAN)
                        .rounding(9.),
                )
                .clicked()
            {
                self.status = save(self.doc.export(x, &q), "html");
            }
            ui.label(txt(
                "HTML stampabile o salvabile in PDF dal browser.",
                13.,
                ICE,
            ));
        });
    }
}
impl eframe::App for App {
    fn update(&mut self, ctx: &Context, _: &mut eframe::Frame) {
        TopBottomPanel::top("header")
            .exact_height(69.)
            .frame(
                Frame::none()
                    .fill(WHITE)
                    .inner_margin(Margin::symmetric(26., 10.)),
            )
            .show(ctx, |ui| {
                ui.horizontal(|ui| {
                    ui.image((self.logo.id(), vec2(49., 49.)));
                    ui.label(txt("Price3D", 25., NAVY).strong());
                    ui.separator();
                    ui.label(txt("Preventivi di stampa", 16., SUB));
                    ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                        if button(ui, "Salva progetto", true) {
                            self.status = match parse(&self.doc.raw) {
                                Ok(_) => save(self.doc.encode(), "price3d"),
                                Err(e) => e,
                            };
                        }
                        if button(ui, "Apri", false) {
                            if let Some(p) = rfd::FileDialog::new()
                                .add_filter("Price3D", &["price3d"])
                                .pick_file()
                            {
                                match fs::read_to_string(p)
                                    .map_err(|e| e.to_string())
                                    .and_then(|s| Doc::decode(&s))
                                {
                                    Ok(d) => {
                                        self.pending = Some(d);
                                        self.tab = 0;
                                        self.status.clear();
                                    }
                                    Err(e) => self.status = e,
                                }
                            }
                        }
                        if button(ui, "+ Nuovo", false) {
                            self.pending = Some(Doc::default());
                        }
                    });
                });
            });
        if self.pending.is_some() {
            Window::new("Sostituire il progetto corrente?")
                .collapsible(false)
                .resizable(false)
                .anchor(Align2::CENTER_CENTER, Vec2::ZERO)
                .show(ctx, |ui| {
                    ui.label("Le modifiche non salvate andranno perse.");
                    ui.horizontal(|ui| {
                        if button(ui, "Annulla", false) {
                            self.pending = None;
                        }
                        if button(ui, "Continua", true) {
                            self.doc = self.pending.take().unwrap();
                            self.status.clear();
                            self.tab = 0;
                            self.pending = None;
                        }
                    });
                });
        }
        if !self.status.is_empty() {
            TopBottomPanel::bottom("status").show(ctx, |ui| {
                ui.label(&self.status);
            });
        }
        CentralPanel::default()
            .frame(Frame::none().fill(BG).inner_margin(20.))
            .show(ctx, |ui| {
                ScrollArea::vertical()
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        let w = ui.available_width();
                        let side = (w * 0.36).clamp(345., 440.);
                        ui.horizontal_top(|ui| {
                            ui.spacing_mut().item_spacing.x = 16.;
                            ui.allocate_ui_with_layout(
                                vec2(w - side - 16., 0.),
                                Layout::top_down(Align::Min),
                                |ui| {
                                    ui.spacing_mut().item_spacing.x = 10.;
                                    self.form(ui);
                                },
                            );
                            ui.allocate_ui_with_layout(
                                vec2(side, 0.),
                                Layout::top_down(Align::Min),
                                |ui| {
                                    ui.spacing_mut().item_spacing.x = 10.;
                                    self.summary(ui);
                                },
                            );
                        });
                    });
            });
    }
}
#[test]
fn roundtrip() {
    let d = Doc {
        client: "<script>".into(),
        ..Doc::default()
    };
    let loaded = Doc::decode(&d.encode()).unwrap();
    assert_eq!(loaded.raw, d.raw);
    let x = parse(&loaded.raw).unwrap();
    let html = loaded.export(x, &x.quote());
    assert!(html.contains("&lt;script&gt;"));
    assert!(!html.contains("<script>"));
}
