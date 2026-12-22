#![windows_subsystem = "windows"]
mod document;
mod model;
mod pdf;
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
const COLORS: [Color32; 7] = [
    CYAN,
    Color32::from_rgb(255, 199, 97),
    Color32::from_rgb(109, 166, 255),
    Color32::from_rgb(255, 139, 123),
    Color32::from_rgb(177, 149, 255),
    Color32::from_rgb(126, 222, 163),
    Color32::from_rgb(255, 154, 204),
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
            let (company, status) = match company_logo().and_then(|path| {
                if path.try_exists().map_err(|e| e.to_string())? {
                    Photo::new(&read_file(&path)?).map(Some)
                } else {
                    Ok(None)
                }
            }) {
                Ok(logo) => (logo, String::new()),
                Err(e) => (None, format!("Logo aziendale non caricato · {e}")),
            };
            Ok(Box::new(App {
                company,
                logo: ctx.load_texture("Price3D", img, TextureOptions::LINEAR),
                doc: Doc::default(),
                tab: 0,
                status,
                pending: None,
            }))
        }),
    )
}
fn read_file(path: &std::path::Path) -> Result<Vec<u8>, String> {
    if fs::metadata(path).map_err(|e| e.to_string())?.len() > 40_000_000 {
        return Err("File oltre 40 MB".into());
    }
    fs::read(path).map_err(|e| e.to_string())
}
fn company_logo() -> Result<std::path::PathBuf, String> {
    use std::{env, path::PathBuf};
    #[cfg(windows)]
    let root = env::var_os("LOCALAPPDATA").map(PathBuf::from);
    #[cfg(target_os = "macos")]
    let root = env::var_os("HOME").map(|p| PathBuf::from(p).join("Library/Application Support"));
    #[cfg(not(any(windows, target_os = "macos")))]
    let root = env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| env::var_os("HOME").map(|p| PathBuf::from(p).join(".config")));
    Ok(root
        .ok_or("Cartella dati non disponibile")?
        .join("Price3D")
        .join("azienda.png"))
}
struct App {
    company: Option<Photo>,
    logo: TextureHandle,
    doc: Doc,
    tab: usize,
    status: String,
    pending: Option<(Doc, bool)>,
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
fn save(data: impl AsRef<[u8]>, ext: &str) -> String {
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
    fn branding(&mut self, ui: &mut Ui) {
        ui.separator();
        ui.label(txt("Logo aziendale", 16., NAVY).strong());
        ui.label(txt(
            "Usato per tutti i preventivi su questo dispositivo.",
            14.,
            SUB,
        ));
        if let Some(p) = &mut self.company {
            p.show(ui);
        }
        ui.horizontal(|ui| {
            if button(
                ui,
                if self.company.is_some() {
                    "Cambia logo"
                } else {
                    "Importa logo"
                },
                false,
            ) {
                if let Some(path) = rfd::FileDialog::new()
                    .add_filter("Logo", &["png", "jpg", "jpeg", "webp"])
                    .pick_file()
                {
                    let result = (|| -> Result<Photo, String> {
                        let photo = Photo::new(&read_file(&path)?)?;
                        let dest = company_logo()?;
                        fs::create_dir_all(dest.parent().unwrap()).map_err(|e| e.to_string())?;
                        let temp = dest.with_extension(format!("{}.tmp", std::process::id()));
                        fs::write(&temp, &photo.png)
                            .and_then(|_| fs::rename(temp, dest))
                            .map_err(|e| e.to_string())?;
                        Ok(photo)
                    })();
                    match result {
                        Ok(p) => {
                            self.company = Some(p);
                            self.status = "Logo aziendale salvato".into();
                        }
                        Err(e) => self.status = e,
                    }
                }
            }
            if self.company.is_some() && button(ui, "Rimuovi logo", false) {
                match company_logo().and_then(|p| fs::remove_file(p).map_err(|e| e.to_string())) {
                    Ok(()) => {
                        self.company = None;
                        self.status = "Logo rimosso".into();
                    }
                    Err(e) => self.status = e,
                }
            }
        });
    }
    fn form(&mut self, ui: &mut Ui) {
        let w = ui.available_width() - 44.;
        let col = (w - 10.) / 2.;
        card(WHITE).show(ui, |ui| {
            ui.set_width(w);
            ui.horizontal(|ui| {
                ui.label(txt("Dettagli del preventivo", 21., NAVY).strong());
                ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                    if button(
                        ui,
                        if self.doc.photo.is_some() {
                            "Cambia immagine"
                        } else {
                            "+ Immagine"
                        },
                        false,
                    ) {
                        if let Some(path) = rfd::FileDialog::new()
                            .add_filter("Foto", &["jpg", "jpeg", "png", "webp"])
                            .pick_file()
                        {
                            match read_file(&path).and_then(|b| Photo::new(&b)) {
                                Ok(p) => {
                                    self.doc.photo = Some(p);
                                    self.status.clear();
                                }
                                Err(e) => self.status = e,
                            }
                        }
                    }
                });
            });
            ui.horizontal(|ui| {
                field(
                    ui,
                    "Progetto",
                    "",
                    &mut self.doc.info[0],
                    col,
                    "Nome progetto",
                );
                field(ui, "Cliente", "", &mut self.doc.info[1], col, "Facoltativo");
            });
            if let Some(photo) = &mut self.doc.photo {
                let mut remove = false;
                ui.horizontal(|ui| {
                    photo.show(ui);
                    ui.label(txt("Inclusa nel preventivo", 14., SUB));
                    remove = button(ui, "Rimuovi", false);
                });
                if remove {
                    self.doc.photo = None;
                }
            }
        });
        ui.add_space(6.);
        card(WHITE).show(ui,|ui|{
ui.set_width(w);
ui.horizontal(|ui|{for (i,label) in ["Stampe","Macchina","Extra e lavoro","Preventivo"].iter().enumerate(){if button(ui,label,self.tab==i){self.tab=i;}}});
ui.add_space(5.);
let d=&mut self.doc;
match self.tab{
0=>{
ui.label(txt("Una riga per file o piatto. Durata in ore decimali o h:mm.",14.,SUB));
let mut remove=None;
let count=d.prints.len();
for (i,row) in d.prints.iter_mut().enumerate(){
ui.push_id(("print",i),|ui|{
ui.horizontal(|ui|{
ui.label(txt(format!("Stampa {:02}",i+1),17.,BLUE).strong());
if count>1 && ui.small_button("Rimuovi").clicked(){remove=Some(i);}
});
for pair in [[0,1],[2,3],[4,5]]{ui.horizontal(|ui|{for j in pair{field(ui,PRINT[j].0,PRINT[j].1,&mut row[j],col,if j==0{"Nome del progetto"}else{""});}});}
ui.separator();
});
}
if let Some(i)=remove{d.prints.remove(i);}
if count<1000 && button(ui,"+ Aggiungi stampa",false){d.prints.push(["","PLA","20","0","0","1"].map(String::from));}
}
1=>{
for pair in [[0,1],[2,3],[4,5]]{ui.horizontal(|ui|{for i in pair{field(ui,SETTINGS[i].0,SETTINGS[i].1,&mut d.settings[i],col,"");}});}
ui.label(txt("Gli scarti incidono su filamento, energia, ammortamento e manutenzione. Vita utile a zero disattiva l’ammortamento.",14.,SUB));
}
2=>{
ui.label(txt("Lavoro manuale dell’intero ordine",17.,NAVY).strong());
ui.horizontal(|ui|{for i in [7,6]{field(ui,SETTINGS[i].0,SETTINGS[i].1,&mut d.settings[i],col,"");}});
ui.separator();
ui.label(txt("Accessori e materiali extra",17.,NAVY).strong());
let mut remove=None;
for (i,row) in d.extras.iter_mut().enumerate(){
ui.push_id(("extra",i),|ui|{
ui.horizontal(|ui|{field(ui,EXTRA[0].0,"",&mut row[0],w-110.,"Es. calamite");if button(ui,"Rimuovi",false){remove=Some(i);}});
ui.horizontal(|ui|{for j in [1,2]{field(ui,EXTRA[j].0,EXTRA[j].1,&mut row[j],col,"");}});ui.separator();
});}
if let Some(i)=remove{d.extras.remove(i);}
if d.extras.len()<1000 && button(ui,"+ Aggiungi accessorio",false){d.extras.push(["","1","0"].map(String::from));}
}
_=>{
ui.horizontal(|ui|{for i in [8,9]{field(ui,SETTINGS[i].0,SETTINGS[i].1,&mut d.settings[i],col,"");}});
ui.label(txt("Il ricarico si applica al costo completo. Lo sconto è in euro.",14.,SUB));
ui.separator();
for pair in [[2,3],[4,5]]{ui.horizontal(|ui|{for i in pair{field(ui,["Emesso da","Contatti","Data","Numero preventivo"][i-2],"",&mut d.info[i],col,"Facoltativo");}});}
field(ui,"Note e pagamento","",&mut d.info[6],w,"");
self.branding(ui);
}
}
});
    }

    fn summary(&mut self, ui: &mut Ui) {
        let w = ui.available_width() - 44.;
        card(NAVY).show(ui, |ui| {
            ui.set_width(w);
            ui.spacing_mut().item_spacing.y = 9.;
            ui.label(txt("TOTALE PREVENTIVO", 13., CYAN).strong());
            let q = match self.doc.quote() {
                Ok(x) => x,
                Err(e) => {
                    ui.label(txt(e, 16., WHITE));
                    return;
                }
            };

            ui.label(txt(money(q.total), 41., WHITE).strong());
            ui.label(txt(
                format!(
                    "Margine sul totale   {:.1}%",
                    if q.total > 0. {
                        100. * q.gain / q.total
                    } else {
                        0.
                    }
                )
                .replace('.', ","),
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
            for i in 0..7 {
                line(ui, LABELS[i], money(q.costs[i]), Some(COLORS[i]));
            }
            ui.separator();
            line(ui, "Costi vivi", money(q.live), None);
            line(ui, "Totale costi", money(q.cost), None);
            line(ui, "Ricarico", money(q.markup), None);
            line(ui, "Prezzo di vendita", money(q.sale), None);
            line(ui, "Sconto", money(q.discount), None);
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
                    "{} h {:02} min   /   {:.1} g   •   {} / h",
                    mins / 60,
                    mins % 60,
                    q.weight,
                    money(if q.time > 0. { q.live / q.time } else { 0. })
                )
                .replace('.', ","),
                13.,
                ICE,
            ));
            ui.add_space(7.);
            if ui
                .add_sized(
                    [w, 43.],
                    Button::new(txt("Esporta PDF", 16., NAVY).strong())
                        .fill(CYAN)
                        .rounding(9.),
                )
                .clicked()
            {
                self.status = match pdf::export(&self.doc, &q, self.company.as_ref()) {
                    Ok(bytes) => save(bytes, "pdf"),
                    Err(e) => e,
                };
            }
            if button(ui, "Esporta HTML", false) {
                self.status = save(self.doc.html(&q, self.company.as_ref()), "html");
            }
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
                            self.status = match self.doc.quote() {
                                Ok(_) => save(self.doc.encode(), "price3d"),
                                Err(e) => e,
                            };
                        }
                        if button(ui, "Apri", false) {
                            if let Some(p) = rfd::FileDialog::new()
                                .add_filter("Price3D", &["price3d"])
                                .pick_file()
                            {
                                match read_file(&p).and_then(|s| {
                                    Doc::decode(&s).map(|d| (d, s.starts_with(b"Price3D/2")))
                                }) {
                                    Ok(d) => {
                                        self.pending = Some(d);
                                    }
                                    Err(e) => self.status = e,
                                }
                            }
                        }
                        if button(ui, "+ Nuovo", false) {
                            self.pending = Some((Doc::default(), false));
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
                            let (doc,legacy)=self.pending.take().unwrap(); self.doc=doc; self.status=if legacy{"Progetto precedente · Scarti e prezzi ricalcolati. Controlla i valori.".into()}else{String::new()};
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
                        ui.add_space(8.);
                        card(WHITE).show(ui, |ui| {
                            ui.set_width(w - 44.);
                            for line in document::NOTICES.lines() {
                                ui.label(txt(line, 14., SUB));
                            }
                        });
                    });
            });
    }
}
