package it.price3d;

import java.util.Locale;

final class Pricing {
    static { System.loadLibrary("price3d"); }
    static native double material(double price,double grams);
    static native double energy(double time,double kw,double kwh);
    static native double depreciation(double time,double price,double life);
    static native double amount(double qty,double rate);
    static native double base(double material,double energy,double depreciation,double upkeep);
    static native double percentage(double cost,double rate);
    static native double sum(double a,double b,double c);
    static native double difference(double a,double b);

    static double number(String value,String name) {
        try {
            String s=value.trim().replace(',','.');
            if (s.matches("[0-9]+:[0-9]+") && (name.equals("Durata") || name.equals("Ore di lavoro"))) {
                String[] parts=s.split(":");
                int h=Integer.parseInt(parts[0]), m=Integer.parseInt(parts[1]);
                if (h<=1000000 && m<60) return h+m/60.0;
            } else if (s.matches("[+]?(?:[0-9]+\\.?[0-9]*|\\.[0-9]+)(?:[eE][+-]?[0-9]+)?")) {
                double d=Double.parseDouble(s);
                if (d>=0 && d<=1000000) return d;
            }
        } catch (NumberFormatException ignored) {}
        throw new IllegalArgumentException("Controlla «"+name+"»");
    }
    static String money(double x) {
        return String.format(Locale.ITALY,"%.2f €",Math.copySign(Math.round(Math.abs(x)*100*(1+Math.ulp(1.0)))/100.,x)+0.);
    }
    final double sale, discount, total;
    final String summary;
    Pricing(Core d) {
        String[] names={"Energia","Potenza","Acquisto","Vita utile","Manutenzione","Scarti","Tariffa","Ore di lavoro","Ricarico","Sconto"};
        double[] p=new double[10];
        for(int i=0;i<10;i++) p[i]=number(d.settings[i],names[i]);
        double time=0, grams=0, filament=0, extras=0;
        for(String[] r:d.prints) {
            double n=number(r[5],"Ripetizioni");
            if(n<1 || n!=Math.floor(n)) throw new IllegalArgumentException("Ripetizioni intere da 1 in su");
            double g=amount(number(r[3],"Peso"),n);
            grams+=g;
            time+=amount(number(r[4],"Durata"),n);
            filament+=material(number(r[2],"Prezzo"),g);
        }
        for(String[] r:d.extras) extras+=amount(number(r[1],"Quantità"),number(r[2],"Prezzo unitario"));
        double power=energy(time,p[1],p[0]), amort=p[3]>0?depreciation(time,p[2],p[3]):0;
        double upkeep=amount(time,p[4]), base=base(filament,power,amort,upkeep);
        double scrap=percentage(base,p[5]), live=sum(base,scrap,extras), work=amount(p[7],p[6]);
        double cost=sum(live,work,0), markup=percentage(cost,p[8]);
        sale=sum(cost,markup,0);
        discount=p[9];
        if(!Double.isFinite(sale) || sale>1e12) throw new IllegalArgumentException("Controlla importi e durata");
        if(discount>sale+1e-9) throw new IllegalArgumentException("Lo sconto supera il prezzo di vendita");
        total=Math.max(0,difference(sale,discount));
        double gain=difference(total,cost);
        String[] labels={"Filamento","Energia","Ammortamento","Manutenzione","Scarti e prove","Accessori","Lavoro manuale",
            "Costi vivi","Costo completo","Ricarico","Prezzo di vendita","Sconto","Guadagno"};
        double[] values={filament,power,amort,upkeep,scrap,extras,work,live,cost,markup,sale,discount,gain};
        StringBuilder text=new StringBuilder(money(total)).append(String.format(Locale.ITALY,"\n%.1f g   ·   %.2f h",grams,time));
        for(int i=0;i<labels.length;i++) text.append("\n").append(labels[i]).append("    ").append(money(values[i]));
        if(total>0) text.append(String.format(Locale.ITALY,"\nMargine    %.1f%%",gain/total*100));
        summary=text.toString();
    }
}
