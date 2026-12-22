package it.price3d;

import android.graphics.*;
import android.graphics.pdf.PdfDocument;
import java.io.*;
import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

final class QuoteExport {
    private static final int INK=0xff12293d, TEAL=0xff00646b, DIM=0xff405769, PALE=0xffebf5f5;
    private final Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final PdfDocument pdf;
    private final Bitmap logo;
    private PdfDocument.Page page;
    private Canvas canvas;
    private int y, number;

    static byte[] html(Core data,byte[] logo,String[] notices) {
        String html=new String(data.html(),UTF_8);
        if(logo.length>0) {
            String image="<img alt='Logo aziendale' style='margin:0 0 15px;max-width:180px;max-height:80px;border-radius:0' src='data:image/png;base64,"
                + Base64.getEncoder().encodeToString(logo)+"'>";
            html=html.replace("<header>","<header>"+image);
        }
        // The shared Rust exporter already includes the notices.
        if(!html.contains("<footer")) {
            StringBuilder footer=new StringBuilder("<footer style='break-inside:avoid;border-top:1px solid #dae3ef;margin-top:24px;color:#42596a;font-size:13px'>");
            for(String s:notices) footer.append("<p>").append(s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")).append("</p>");
            html=html.replace("</html>",footer+"</footer></html>");
        }
        return html.getBytes(UTF_8);
    }

    private QuoteExport(PdfDocument pdf,byte[] bytes) {
        this.pdf=pdf;
        logo=bytes.length==0?null:BitmapFactory.decodeByteArray(bytes,0,bytes.length);
    }
    static void write(Core data,byte[] logo,String[] notices,OutputStream out) throws IOException {
        PdfDocument pdf=new PdfDocument();
        try {
            QuoteExport export=new QuoteExport(pdf,logo);
            try { export.draw(data,notices); }
            finally { if(export.page!=null) pdf.finishPage(export.page); }
            pdf.writeTo(out);
        } finally { pdf.close(); }
    }
    private void text(String s,int x,int baseline,int size,int color) {
        pen.setTextSize(size);
        pen.setColor(color);
        canvas.drawText(s,x,baseline,pen);
    }
    private void right(String s,int right,int baseline,int size,int color) {
        pen.setTextSize(size);
        text(s,right-Math.round(pen.measureText(s)),baseline,size,color);
    }
    private void rect(int top,int height,int color) {
        pen.setColor(color);
        canvas.drawRect(44,top,551,top+height,pen);
    }
    private void picture(Bitmap img,int top,int width,int height) {
        float scale=Math.min((float)width/img.getWidth(),(float)height/img.getHeight());
        canvas.drawBitmap(img,null,new RectF(44,top,44+scale*img.getWidth(),top+scale*img.getHeight()),pen);
    }
    private void newPage() {
        if(page!=null) pdf.finishPage(page);
        page=pdf.startPage(new PdfDocument.PageInfo.Builder(595,842,++number).create());
        canvas=page.getCanvas();
        rect(32,3,TEAL);
        if(logo!=null) picture(logo,46,160,48);
        right("PREVENTIVO",551,72,21,TEAL);
        rect(790,1,PALE);
        text("Preventivo non fiscale. Importi in euro.",44,807,9,DIM);
        right("Pagina "+number,551,807,9,DIM);
        y=110;
    }
    private void room(int height) { if(y+height>780) newPage(); }
    private List<String> wrap(String value,int size,int width) {
        pen.setTextSize(size);
        List<String> lines=new ArrayList<>();
        String s=value.trim();
        int start=0;
        while(start<s.length()) {
            int end=start+pen.breakText(s,start,s.length(),true,width,null);
            if(end<=start) end=s.offsetByCodePoints(start,1);
            if(end<s.length() && s.charAt(end)!=' ') {
                int space=s.lastIndexOf(' ',end);
                if(space>start) end=space;
            }
            lines.add(s.substring(start,end));
            start=end;
            while(start<s.length() && s.charAt(start)==' ') start++;
        }
        return lines;
    }
    private void paragraph(String s,int size,int color) {
        for(String line:wrap(s,size,505)) {
            room(size+5);
            text(line,44,y+size,size,color);
            y+=size+5;
        }
    }
    private void table() {
        room(52);
        rect(y,25,TEAL);
        text("Descrizione",53,y+17,11,Color.WHITE);
        text("Materiale / tipo",326,y+17,11,Color.WHITE);
        text("Quantità",485,y+17,11,Color.WHITE);
        y+=25;
    }
    private void row(String name,String material,String qty) {
        List<String> a=wrap(name,11,260),b=wrap(material,11,146),c=wrap(qty,11,57);
        int n=Math.max(1,Math.max(a.size(),Math.max(b.size(),c.size())));
        for(int i=0;i<n;i++) {
            if(y+26>780) { newPage(); table(); }
            if(i<a.size()) text(a.get(i),53,y+17,11,INK);
            if(i<b.size()) text(b.get(i),326,y+17,11,INK);
            if(i<c.size()) text(c.get(i),485,y+17,11,INK);
            y+=16;
        }
        y+=9;
        rect(y,1,PALE);
    }
    private void draw(Core d,String[] notices) {
        String[] values=d.amounts();
        newPage();
        String[] info=d.info;
        paragraph(info[5]+(info[5].isEmpty() || info[4].isEmpty()?"":" / ")+info[4],11,TEAL);
        paragraph(info[2],13,INK);
        paragraph(info[3],10,DIM);
        y+=12;
        paragraph(info[0],22,INK);
        if(!info[1].isEmpty()) paragraph("Cliente · "+info[1],12,DIM);
        y+=14;
        if(d.photo.length>0) {
            room(196);
            picture(BitmapFactory.decodeByteArray(d.photo,0,d.photo.length),y,507,130);
            y+=144;
        }
        table();
        for(String[] r:d.prints) row(r[0].isEmpty()?info[0]:r[0],r[1],r[5]);
        for(String[] r:d.extras) if(Double.parseDouble(r[1].trim().replace(',','.'))>0) row(r[0],"Accessorio",r[1]);
        int height=0;
        for(String s:notices) height+=wrap(s,10,505).size()*15+5;
        room((values[1].isEmpty()?62:100)+Math.min(150,wrap(info[6],11,505).size()*16)+height+24);
        y+=14;
        if(!values[1].isEmpty()) {
            text("Prezzo di vendita",44,y+12,11,DIM);
            right(values[0],551,y+12,11,INK);
            y+=19;
            text("Sconto",44,y+12,11,DIM);
            right(values[1],551,y+12,11,INK);
            y+=19;
        }
        rect(y,36,PALE);
        text("Totale da pagare",53,y+24,15,TEAL);
        right(values[2],541,y+24,17,TEAL);
        y+=48;
        paragraph(info[6],11,INK);
        room(height+24);
        y=780-height;
        rect(y-10,1,TEAL);
        for(String s:notices) { paragraph(s,10,DIM); y+=5; }
    }
}
