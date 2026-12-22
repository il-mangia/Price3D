pub const LABELS: [&str; 7] = [
    "Filamento",
    "Energia",
    "Ammortamento",
    "Manutenzione",
    "Scarti e prove",
    "Accessori",
    "Lavoro manuale",
];
pub const SETTINGS: [(&str, &str); 10] = [
    ("Energia elettrica", "€/kWh"),
    ("Potenza media", "kW"),
    ("Acquisto stampante", "€"),
    ("Vita utile", "h"),
    ("Manutenzione", "€/h"),
    ("Scarti e prove", "%"),
    ("Tariffa lavoro", "€/h"),
    ("Ore di lavoro", "h"),
    ("Ricarico", "%"),
    ("Sconto", "€"),
];
pub const PRINT: [(&str, &str); 6] = [
    ("Descrizione", ""),
    ("Filamento", ""),
    ("Prezzo", "€/kg"),
    ("Peso", "g"),
    ("Durata", "h"),
    ("Ripetizioni", "×"),
];
pub const EXTRA: [(&str, &str); 3] = [
    ("Accessorio", ""),
    ("Quantità", ""),
    ("Prezzo unitario", "€"),
];
pub struct Doc {
    pub info: [String; 7],
    pub settings: [String; 10],
    pub prints: Vec<[String; 6]>,
    pub extras: Vec<[String; 3]>,
    pub photo: Option<Photo>,
}
pub struct Photo {
    pub png: Vec<u8>,
    #[cfg(feature = "desktop-ui")]
    pub texture: Option<eframe::egui::TextureHandle>,
}
impl Default for Doc {
    fn default() -> Self {
        Self {
            info: [
                "Stampa personalizzata",
                "",
                "",
                "",
                "",
                "",
                "Pagamento alla consegna",
            ]
            .map(String::from),
            settings: [
                "0,35", "0,35", "439", "2500", "0,30", "20", "20", "0", "100", "0",
            ]
            .map(String::from),
            prints: vec![["", "PLA", "20", "0", "0", "1"].map(String::from)],
            extras: vec![],
            photo: None,
        }
    }
}
pub struct Quote {
    pub costs: [f64; 7],
    pub live: f64,
    pub cost: f64,
    pub markup: f64,
    pub sale: f64,
    pub discount: f64,
    pub total: f64,
    pub gain: f64,
    pub time: f64,
    pub weight: f64,
}
fn number(s: &str, label: &str) -> Result<f64, String> {
    let s = s.trim().replace(',', ".");
    if let Some((h, m)) = s
        .split_once(':')
        .filter(|_| matches!(label, "Durata" | "Ore di lavoro"))
    {
        if let (Ok(hours), Ok(minutes)) = (h.parse::<u32>(), m.parse::<u32>()) {
            if minutes < 60 && hours <= 1_000_000 {
                return Ok(hours as f64 + minutes as f64 / 60.);
            }
        }
    }
    s.parse::<f64>()
        .ok()
        .filter(|v| v.is_finite() && (0.0..=1e6).contains(v))
        .ok_or_else(|| format!("Controlla «{label}»"))
}
impl Doc {
    pub fn quote(&self) -> Result<Quote, String> {
        let mut params = [0.; 10];
        for (i, v) in self.settings.iter().enumerate() {
            params[i] = number(v, SETTINGS[i].0)?;
        }
        let [kwh, kw, machine, life, maintenance, waste, rate, labor, percent, discount] = params;
        let (mut material, mut weight, mut time, mut extras) = (0., 0., 0., 0.);
        for (i, row) in self.prints.iter().enumerate() {
            let read = |j: usize| {
                number(&row[j], PRINT[j].0).map_err(|e| format!("Stampa {} · {e}", i + 1))
            };
            let n = read(5)?;
            if n < 1. || n.fract() != 0. {
                return Err(format!("Stampa {} · Ripetizioni intere da 1 in su", i + 1));
            }
            let g = read(3)? * n;
            material += read(2)? * g / 1000.;
            weight += g;
            time += read(4)? * n;
        }
        for (i, row) in self.extras.iter().enumerate() {
            let read = |j: usize| {
                number(&row[j], EXTRA[j].0).map_err(|e| format!("Accessorio {} · {e}", i + 1))
            };
            extras += read(1)? * read(2)?;
        }
        // Calcolatore B60:B70. Keep full precision until display.
        let power = time * kw * kwh;
        let depreciation = if life > 0. { time * machine / life } else { 0. };
        let upkeep = time * maintenance;
        let base = material + power + depreciation + upkeep;
        let scrap = base * waste / 100.;
        let live = base + scrap + extras;
        let work = labor * rate;
        let cost = live + work;
        let markup = cost * percent / 100.;
        let sale = cost + markup;
        if !sale.is_finite() || sale > 1e12 {
            return Err("Controlla importi e durata".into());
        }
        if discount > sale + 1e-9 {
            return Err("Lo sconto supera il prezzo di vendita".into());
        }
        let total = (sale - discount).max(0.);
        Ok(Quote {
            costs: [material, power, depreciation, upkeep, scrap, extras, work],
            live,
            cost,
            markup,
            sale,
            discount,
            total,
            gain: total - cost,
            time,
            weight,
        })
    }
}
pub fn money(v: f64) -> String {
    let rounded = (v * 100. + v.signum() * v.abs() * 100. * f64::EPSILON).round() / 100.;
    format!("{:.2} €", rounded + 0.).replace('.', ",")
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn workbook() {
        let mut d = Doc::default();
        d.prints[0] = ["Esempio", "PLA", "20", "55", "2", "1"].map(String::from);
        d.settings[7] = "0,1".into();
        d.settings[9] = "0,25".into();
        let q = d.quote().unwrap();
        for (v, expected) in q
            .costs
            .into_iter()
            .chain([q.live, q.cost, q.markup, q.sale, q.total, q.gain / q.total])
            .zip([
                1.1,
                0.245,
                0.3512,
                0.6,
                0.45924,
                0.,
                2.,
                2.75544,
                4.75544,
                4.75544,
                9.51088,
                9.26088,
                0.48650236262644586,
            ])
        {
            assert!((v - expected).abs() < 1e-10)
        }
        assert_eq!(money(q.total), "9,26 €");
        assert_eq!(money(q.costs[1]), "0,25 €");
    }
    #[test]
    fn multiple() {
        let mut d = Doc::default();
        d.settings[3] = "0".into();
        d.prints
            .push(["A", "PETG", "30", "50", "1:30", "2"].map(String::from));
        d.extras.push(["Viti", "3", "0,50"].map(String::from));
        let q = d.quote().unwrap();
        assert_eq!(q.time, 3.);
        assert_eq!(q.costs[2], 0.);
        assert_eq!(q.weight, 100.);
        assert_eq!(q.costs[0], 3.);
        assert_eq!(q.costs[5], 1.5);
        assert!((q.sale - 13.242).abs() < 1e-9);
    }
    #[test]
    fn invalid() {
        for s in ["1:65", "NaN", "-3", ""] {
            let mut d = Doc::default();
            d.prints[0][4] = s.into();
            assert!(d.quote().is_err());
        }
    }
}
