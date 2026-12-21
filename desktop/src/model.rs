pub const GROUPS: [&str; 4] = ["Stampa", "Macchina", "Lavoro", "Vendita"];
// One definition drives input validation, persistence and the form.
macro_rules! fields{
 ($($key:ident,$label:literal,$unit:literal,$initial:literal,$group:literal;)+)=>{
 #[derive(Clone,Copy)]
 pub struct Inputs {$(pub $key:f64,)+}
 pub const FIELDS:&[(&str,&str,&str,usize)]=&[$(($label,$unit,$initial,$group),)+];
 pub fn parse(raw:&[String])->Result<Inputs,String>{
 if raw.len()!=FIELDS.len(){return Err("Formato sconosciuto".into())}
 let mut iter=raw.iter();
 $(let $key=iter.next().unwrap().trim().replace(',',".").parse::<f64>().ok().filter(|v|v.is_finite() && (0.0..=1_000_000.).contains(v)).ok_or_else(||format!("{} · {} non valido",GROUPS[$group],$label))?;)+
 validate(Inputs{$($key,)+})
 }
 }
}
fn validate(x: Inputs) -> Result<Inputs, String> {
    if x.qty < 1. || x.qty.fract() != 0. {
        return Err("Stampa · Inserisci una quantità intera positiva".into());
    }
    if x.minutes >= 60. || x.hours.fract() != 0. {
        return Err("Stampa · Usa ore intere e minuti da 0 a 59".into());
    }
    if x.life < 0.01 {
        return Err("Macchina · Indica la vita utile in ore".into());
    }
    if x.failure >= 100. || x.fee >= 100. || x.discount > 100. || x.vat > 100. {
        return Err("Controlla le percentuali di errore, commissione, sconto e IVA".into());
    }
    if !x.quote().total.is_finite() || x.quote().total > 1e12 {
        return Err("Controlla i valori inseriti".into());
    }
    Ok(x)
}
fields! {
qty,"Quantità","pz","1",0;
hours,"Ore di stampa","h","3",0;
minutes,"Minuti aggiuntivi","min","30",0;
grams,"Filamento","g","85",0;
price,"Prezzo filamento","€/kg","22",0;
support,"Supporti / secondo colore","g","0",0;
support_price,"Prezzo secondo materiale","€/kg","22",0;
waste,"Scarto extra","%","5",0;
failure,"Probabilità di fallimento","%","3",0;
watts,"Potenza media","W","120",1;
kwh,"Tariffa energia","€/kWh","0,30",1;
machine,"Acquisto stampante","€","500",1;
life,"Vita utile","h","5000",1;
maintenance,"Manutenzione","€/h","0,04",1;
overhead,"Spese di laboratorio","€/h","0",1;
design,"Progettazione / ordine","min","0",2;
design_rate,"Tariffa progettazione","€/h","30",2;
setup,"Preparazione / ordine","min","10",2;
finish,"Finitura / pezzo","min","5",2;
labor,"Tariffa operatore","€/h","20",2;
parts,"Componenti / pezzo","€","0",2;
packing,"Imballo / ordine","€","1",2;
shipping,"Spedizione / ordine","€","0",2;
markup,"Ricarico sui costi","%","40",3;
discount,"Sconto cliente","%","0",3;
fee,"Commissione sull'imponibile","%","0",3;
vat,"IVA","%","0",3;
}
pub const LABELS: [&str; 6] = [
    "Materiali",
    "Energia",
    "Macchina e laboratorio",
    "Ristampe previste",
    "Lavoro",
    "Componenti e logistica",
];
pub struct Quote {
    pub costs: [f64; 6],
    pub cost: f64,
    pub net: f64,
    pub tax: f64,
    pub total: f64,
    pub gain: f64,
    pub fees: f64,
    pub time: f64,
    pub weight: f64,
}
fn cents(v: f64) -> f64 {
    (v * 100.).round() / 100.
}
impl Inputs {
    pub fn quote(self) -> Quote {
        let Self {
            qty,
            hours,
            minutes,
            grams,
            price,
            support,
            support_price,
            waste,
            failure,
            watts,
            kwh,
            machine,
            life,
            maintenance,
            overhead,
            design,
            design_rate,
            setup,
            finish,
            labor,
            parts,
            packing,
            shipping,
            markup,
            discount,
            fee,
            vat,
        } = self;
        let time = (hours + minutes / 60.) * qty;
        let factor = qty * (1. + waste / 100.);
        let weight = (grams + support) * factor;
        let material = (grams * price + support * support_price) * factor / 1000.;
        let power = time * watts * kwh / 1000.;
        let equipment = time * (machine / life + maintenance + overhead);
        let retries = (material + power + equipment) * failure / (100. - failure);
        let work = (design * design_rate + (setup + finish * qty) * labor) / 60.;
        let costs = [
            material,
            power,
            equipment,
            retries,
            work,
            parts * qty + packing + shipping,
        ];
        let cost = costs.iter().sum::<f64>();
        let net = cents(cost * (1. + markup / 100.) * (1. - discount / 100.) / (1. - fee / 100.));
        let tax = cents(net * vat / 100.);
        let fees = cents(net * fee / 100.);
        Quote {
            costs,
            cost,
            net,
            tax,
            total: cents(net + tax),
            gain: net - fees - cost,
            fees,
            time,
            weight,
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn example() -> Inputs {
        parse(&FIELDS.iter().map(|f| f.2.into()).collect::<Vec<_>>()).unwrap()
    }
    #[test]
    fn batch() {
        let mut x = example();
        x.qty = 2.;
        x.failure = 0.;
        x.waste = 0.;
        let q = x.quote();
        assert_eq!(q.time, 7.);
        assert_eq!(q.weight, 170.);
        assert_eq!(cents(q.costs[0]), 3.74);
        assert_eq!(cents(q.costs[1]), 0.25);
        assert_eq!(cents(q.costs[2]), 0.98);
        assert_eq!(cents(q.costs[4]), 6.67);
        assert_eq!(q.costs[5], 1.);
        assert_eq!(q.total, 17.69);
    }
    #[test]
    fn pricing() {
        let mut x = example();
        x.grams = 0.;
        x.hours = 0.;
        x.minutes = 0.;
        x.setup = 0.;
        x.finish = 0.;
        x.shipping = 99.;
        x.markup = 50.;
        x.discount = 10.;
        x.fee = 10.;
        x.vat = 22.;
        let q = x.quote();
        assert_eq!(q.total, 183.);
        assert_eq!(q.gain, 35.);
    }
    #[test]
    fn retries() {
        let mut x = example();
        x.failure = 20.;
        let q = x.quote();
        assert!((q.costs[3] - q.costs[..3].iter().sum::<f64>() / 4.).abs() < 1e-8);
    }
    #[test]
    fn invalid() {
        for (i, v) in [
            (0, "0"),
            (0, "1.2"),
            (2, "60"),
            (3, "NaN"),
            (4, "-1"),
            (8, "100"),
            (12, "0"),
            (25, "100"),
        ] {
            let mut raw = FIELDS.iter().map(|f| f.2.into()).collect::<Vec<_>>();
            raw[i] = v.into();
            assert!(parse(&raw).is_err());
        }
    }
}
