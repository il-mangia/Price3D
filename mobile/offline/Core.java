package it.price3d;

import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Core {
    final String[] info, settings;
    final List<String[]> prints = new ArrayList<>(), extras = new ArrayList<>();
    byte[] photo;
    private int cursor;

    Core() {
        info=new String[]{"Stampa personalizzata","","","","","","Pagamento alla consegna"};
        settings=new String[]{"0,35","0,35","439","2500","0,30","20","20","0","100","0"};
        prints.add(new String[]{"","PLA","20","0","0","1"});
        photo=new byte[0];
    }
    static Core open(byte[] data) {
        Core d=new Core(data);
        d.summary();
        if(d.photo.length!=0) d.image(d.photo);
        return d;
    }
    void image(byte[] data) { photo=PhotoReader.png(data); }
    String summary() { return new Pricing(this).summary; }
    String[] amounts() {
        Pricing p=new Pricing(this);
        return new String[]{Pricing.money(p.sale),p.discount>0?Pricing.money(-p.discount):"",Pricing.money(p.total)};
    }
    private static String esc(String s) {
        return s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;");
    }
    byte[] html() {
        Pricing p=new Pricing(this);
        StringBuilder h=new StringBuilder("<!doctype html><html lang='it'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Preventivo ")
            .append(esc(info[5])).append("</title><style>body{width:90%;max-width:760px;margin:5% auto;font:16px/1.5 sans-serif;color:#10273d;overflow-wrap:anywhere}header{border-top:6px solid #0085a4;padding-top:16px}header,h2{color:#007690}b{float:right}img{display:block;max-width:100%;max-height:270px;margin:18px auto;border-radius:12px}table{width:100%;text-align:left;border-collapse:collapse}th,td{padding:10px;border-bottom:1px solid #dae3ef}</style><header>PRICE3D / PREVENTIVO ")
            .append(esc(info[5])).append("<b>").append(esc(info[4])).append("</b></header><p>")
            .append(esc(info[2])).append(" &nbsp; ").append(esc(info[3])).append("</p><h1>")
            .append(esc(info[0])).append("</h1><p>").append(esc(info[1])).append("</p>");
        if(photo.length>0) h.append("<img alt='Progetto' src='data:image/png;base64,").append(Base64.getEncoder().encodeToString(photo)).append("'>");
        h.append("<table><tr><th>Descrizione</th><th>Materiale / tipo</th><th>Qtà</th></tr>");
        for(String[] r:prints) h.append("<tr><td>").append(esc(r[0].isEmpty()?info[0]:r[0])).append("</td><td>").append(esc(r[1])).append("</td><td>").append(esc(r[5])).append("</td></tr>");
        for(String[] r:extras) if(Pricing.number(r[1],"Quantità")>0)
            h.append("<tr><td>").append(esc(r[0])).append("</td><td>Accessorio</td><td>").append(esc(r[1])).append("</td></tr>");
        h.append("</table>");
        if(p.discount>0) h.append("<p>Prezzo di vendita <b>").append(Pricing.money(p.sale)).append("</b></p><p>Sconto <b>- ").append(Pricing.money(p.discount)).append("</b></p>");
        return h.append("<h2>Totale da pagare <b>").append(Pricing.money(p.total)).append("</b></h2><p>").append(esc(info[6])).append("</p><small>Preventivo non fiscale. Importi in euro.</small></html>").toString().getBytes(UTF_8);
    }

    Core(byte[] data) {
        if (!line(data).equals("Price3D/3")) throw new IllegalArgumentException("Serve un progetto Price3D formato 3. Risalva i vecchi file sul desktop.");
        int n = Integer.parseInt(line(data)), m = Integer.parseInt(line(data));
        if (n < 1 || n > 1000 || m < 0 || m > 1000) throw new IllegalArgumentException("Numero di righe non valido");
        info = row(data, 7);
        settings = row(data, 10);
        for (int i=0; i<n; i++) prints.add(row(data, 6));
        for (int i=0; i<m; i++) extras.add(row(data, 3));
        photo = Arrays.copyOfRange(data, cursor, data.length);
    }

    private String line(byte[] data) {
        int start = cursor;
        while (cursor < data.length && data[cursor] != '\n') cursor++;
        if (cursor == data.length) throw new IllegalArgumentException("Dati incompleti");
        int end=cursor++;
        if(end>start && data[end-1]==13) end--;
        return new String(data,start,end-start,UTF_8);
    }

    private String[] row(byte[] data, int size) {
        String[] result = new String[size];
        for (int i=0; i<size; i++) result[i] = line(data);
        return result;
    }

    byte[] encode(boolean withPhoto) {
        StringBuilder text = new StringBuilder("Price3D/3\n").append(prints.size()).append('\n')
            .append(extras.size()).append('\n');
        List<String[]> rows = new ArrayList<>();
        rows.add(info);
        rows.add(settings);
        rows.addAll(prints);
        rows.addAll(extras);
        for (String[] row : rows)
            for (String field : row) text.append(field.replace('\n',' ').replace('\r',' ')).append('\n');
        byte[] header = text.toString().getBytes(UTF_8);
        if (!withPhoto || photo.length == 0) return header;
        byte[] result = Arrays.copyOf(header, header.length + photo.length);
        System.arraycopy(photo, 0, result, header.length, photo.length);
        return result;
    }
}
