package it.price3d;

import android.app.*;
import android.content.Intent;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.text.*;
import android.util.AtomicFile;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.List;
import java.util.concurrent.*;

public class MainActivity extends Activity {
    private static final int OPEN=1, PHOTO=2, SAVE=3, HTML=4, PDF=5, LOGO=6;
    private AtomicFile companyFile;
    private byte[] company=new byte[0];
    private String[] notices;
    private static final int INK=0xff192e2a, TEAL=0xff306560, PALE=0xfff2f5f3, WHITE=Color.WHITE;
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private Core doc;
    private TextView total, detail;
    private LinearLayout body;
    private ScrollView scroll;
    private int page;
    private AtomicFile draft;

    private int dp(int size) { return Math.round(size * getResources().getDisplayMetrics().density); }
    private GradientDrawable shape(int color, int radius) {
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(color);
        bg.setCornerRadius(dp(radius));
        return bg;
    }
    private LinearLayout box(LinearLayout parent, boolean horizontal) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(horizontal ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        if (parent!=null) parent.addView(l, -1, -2);
        return l;
    }
    private TextView label(LinearLayout parent, String text, int size, int color) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setPadding(0,dp(6),0,dp(2));
        if (size>=18) t.setTypeface(Typeface.DEFAULT_BOLD);
        parent.addView(t,-1,-2);
        return t;
    }
    private Button button(LinearLayout parent, String title, boolean primary, Runnable click) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(title);
        b.setTextSize(14);
        b.setTextColor(primary ? WHITE : TEAL);
        b.setBackground(shape(primary ? TEAL : MINT, 12));
        b.setPadding(dp(4),dp(8),dp(4),dp(8));
        b.setMinimumHeight(dp(48));
        b.setOnClickListener(v -> click.run());
        boolean row = parent.getOrientation()==LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(row ? 0 : -1,-2,row ? 1 : 0);
        lp.setMargins(dp(2),dp(4),dp(2),dp(4));
        parent.addView(b,lp);
        return b;
    }
    private LinearLayout card(String title) {
        LinearLayout c=panel(false);
        text(c,title,18,TEAL,true).setPadding(0,0,0,dp(6));
        return c;
    }
    private void field(LinearLayout parent, String name, String[] row, int i, boolean number) {
        TextView caption = label(parent,name,14,INK);
        EditText e = new EditText(this);
        e.setId(View.generateViewId());
        caption.setLabelFor(e.getId());
        e.setSingleLine(true);
        if (number) {
            e.setKeyListener(android.text.method.DigitsKeyListener.getInstance("0123456789,."));
            e.setRawInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        }
        e.setText(row[i]);
        e.setTextColor(INK);
        e.setTextSize(16);
        GradientDrawable normal=shape(0xfff6f9f8,10);
        normal.setStroke(dp(1),EDGE);
        GradientDrawable focus=shape(WHITE,10);
        focus.setStroke(dp(2),TEAL);
        android.graphics.drawable.StateListDrawable bg=new android.graphics.drawable.StateListDrawable();
        bg.addState(new int[]{android.R.attr.state_focused},focus);
        bg.addState(new int[]{},normal);
        e.setBackground(bg);
        e.setPadding(dp(12),dp(8),dp(12),dp(8));
        e.setMinHeight(dp(48));
        e.setSelectAllOnFocus(number || name.startsWith("Durata") || name.startsWith("Ore di lavoro"));
        parent.addView(e,-1,-2);
        e.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s,int a,int b,int c) {}
            public void onTextChanged(CharSequence s,int a,int b,int c) {}
            public void afterTextChanged(Editable s) { row[i]=s.toString(); refresh(); }
        });
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        companyFile=new AtomicFile(new File(getFilesDir(),"azienda.png"));
        try { company=companyFile.readFully(); }
        catch(FileNotFoundException ignored) {}
        catch(IOException e) { toast("Impossibile caricare il logo aziendale"); }
        try(BufferedReader reader=new BufferedReader(new InputStreamReader(getAssets().open("avvertenze.txt"),"UTF-8"))) {
            notices=reader.lines().toArray(String[]::new);
        } catch(IOException e) { throw new IllegalStateException(e); }
        draft = new AtomicFile(new File(getFilesDir(),"draft"));
        try { doc = new Core(draft.readFully()); }
        catch (Exception ignored) { doc = new Core(); }
        page = state==null ? 0 : state.getInt("page");
        LinearLayout root = box(null,false);
        root.setBackgroundColor(0xff416b68);
        getWindow().setStatusBarColor(0xff416b68);
        getWindow().setNavigationBarColor(0xff416b68);
        getWindow().getDecorView().setSystemUiVisibility(0);
        head=box(root,true);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(dp(13),dp(9),dp(13),dp(9));
        if (android.os.Build.VERSION.SDK_INT>=30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v,insets) -> {
                Insets edges=insets.getInsets(WindowInsets.Type.systemBars() |
                    WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(edges.left,edges.top,edges.right,edges.bottom);
                return insets;
            });
        }

        scroll = new ScrollView(this);
        scroll.setBackgroundColor(PALE);
        scroll.setFocusableInTouchMode(true);
        scroll.setDescendantFocusability(ViewGroup.FOCUS_BEFORE_DESCENDANTS);
        root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        body = box(null,false);
        body.setPadding(dp(13),dp(15),dp(13),dp(20));
        scroll.addView(body);
        footer=box(root,true);
        footer.setBackgroundColor(WHITE);
        footer.setElevation(dp(6));
        footer.setGravity(Gravity.CENTER_VERTICAL);
        footer.setPadding(dp(16),dp(9),dp(16),dp(9));
        setContentView(root);
        render();
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        out.putInt("page",page);
        super.onSaveInstanceState(out);
    }
    @Override protected void onPause() {
        super.onPause();
        FileOutputStream stream=null;
        try {
            stream=draft.startWrite();
            stream.write(doc.encode(true));
            draft.finishWrite(stream);
        } catch (IOException e) {
            draft.failWrite(stream);
            toast("Salvataggio bozza non riuscito");
        }
    }
    private static final String[] TITLES={"Price3D","Stampe","Macchina","Extra e lavoro","Preventivo","Progetto","Riepilogo"};
    private static final int MUTED=0xff556966, MINT=0xffe6f2ed, EDGE=0xffdce6e2;
    private LinearLayout head, footer;
    private int homeOffset;
    private Object backCallback;

    private LinearLayout flex(LinearLayout parent) {
        LinearLayout l=box(null,false);
        parent.addView(l,new LinearLayout.LayoutParams(0,-2,1));
        return l;
    }
    private TextView text(LinearLayout parent,String value,int size,int color,boolean bold) {
        TextView t=label(parent,value,size,color);
        t.setPadding(0,0,0,0);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }
    private LinearLayout panel(boolean row) {
        LinearLayout l=box(body,row);
        l.setGravity(Gravity.CENTER_VERTICAL);
        GradientDrawable bg=shape(WHITE,16);
        bg.setStroke(dp(1),EDGE);
        l.setBackground(bg);
        l.setElevation(dp(1));
        l.setPadding(dp(15),dp(13),dp(15),dp(13));
        ((LinearLayout.LayoutParams)l.getLayoutParams()).bottomMargin=dp(10);
        return l;
    }
    private void tap(View view,Runnable click) {
        view.setForeground(new android.graphics.drawable.RippleDrawable(
            android.content.res.ColorStateList.valueOf(0x24378272),null,shape(WHITE,16)));
        view.setOnClickListener(v->click.run());
    }
    private ImageView image(LinearLayout parent,int size,boolean project) {
        ImageView v=new ImageView(this);
        if(project && doc.photo.length>0) {
            BitmapFactory.Options opts=new BitmapFactory.Options();
            opts.inSampleSize=4;
            v.setImageBitmap(BitmapFactory.decodeByteArray(doc.photo,0,doc.photo.length,opts));
            v.setScaleType(ImageView.ScaleType.CENTER_CROP);
        } else {
            v.setImageResource(getApplicationInfo().icon);
        }
        v.setBackground(shape(WHITE,10));
        v.setClipToOutline(true);
        parent.addView(v,dp(size),dp(size));
        return v;
    }

    // Line icons share a 24-unit coordinate system.
    private View symbol(int id) {
        View icon=new View(this) {
            final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
            @Override protected void onDraw(Canvas c) {
                c.scale(getWidth()/42f,getHeight()/42f);
                c.translate(9,9);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(1.8f);
                p.setStrokeJoin(Paint.Join.ROUND);
                p.setStrokeCap(Paint.Cap.ROUND);
                p.setColor(id==0 ? WHITE : TEAL);
                switch(id) {
                    case 0:
                        c.drawLines(new float[]{4,12,20,12,4,12,11,5,4,12,11,19},p);
                        break;
                    case 1:
                        c.drawLines(new float[]{2,7,12,2,12,2,22,7,22,7,12,12,12,12,2,7,
                            2,12,12,17,12,17,22,12,2,17,12,22,12,22,22,17},p);
                        break;
                    case 2:
                        c.drawRoundRect(2,2,22,22,3,3,p);
                        c.drawLines(new float[]{2,7,22,7,9,7,9,11,9,11,12,14,12,14,15,11,
                            15,11,15,7,6,18,18,18},p);
                        break;
                    case 3:
                        c.drawCircle(12,12,9,p);
                        c.drawLines(new float[]{12,6,12,12,12,12,16,14},p);
                        break;
                    case 4:
                        c.drawRoundRect(5,2,19,22,2,2,p);
                        c.drawLines(new float[]{9,7,15,7,9,12,15,12,9,17,12,17},p);
                        break;
                    default:
                        c.drawLines(new float[]{9,7,14,12,14,12,9,17},p);
                }
            }
        };
        if(id>0 && id<5) icon.setBackground(shape(MINT,12));
        return icon;
    }
    private void go(int target) {
        if(page==0) homeOffset=scroll.getScrollY();
        getSystemService(android.view.inputmethod.InputMethodManager.class)
            .hideSoftInputFromWindow(body.getWindowToken(),0);
        page=target;
        render();
    }
    @Override public void onBackPressed() {
        if(page!=0) go(0); else super.onBackPressed();
    }
    private void navigation() {
        if(android.os.Build.VERSION.SDK_INT>=33) {
            if(backCallback!=null) getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback(
                (android.window.OnBackInvokedCallback)backCallback);
            backCallback=null;
            if(page!=0) {
                android.window.OnBackInvokedCallback action=()->go(0);
                backCallback=action;
                getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT,action);
            }
        }
        head.removeAllViews();
        if(page==0) image(head,38,false);
        else {
            View back=symbol(0);
            back.setContentDescription("Torna alla home");
            head.addView(back,dp(48),dp(48));
            tap(back,()->go(0));
        }
        LinearLayout title=flex(head);
        title.setPadding(dp(page==0?10:2),0,dp(5),0);
        text(title,TITLES[page],19,WHITE,true);
        if(page==0) text(title,"Preventivi di stampa 3D",12,0xffd7ece6,false);
        TextView file=new TextView(this);
        file.setText(page==0?"File  ▾":"Salva");
        file.setTextSize(15);
        file.setTextColor(WHITE);
        file.setGravity(Gravity.CENTER);
        file.setTypeface(Typeface.DEFAULT_BOLD);
        GradientDrawable bg=shape(0x22ffffff,11);
        bg.setStroke(dp(1),0x55ffffff);
        file.setBackground(bg);
        head.addView(file,dp(72),dp(44));
        tap(file,()->{
            if(page!=0) { pick(SAVE); return; }
            PopupMenu popup=new PopupMenu(this,file);
            popup.getMenu().add(0,0,0,"Nuovo progetto");
            popup.getMenu().add(0,OPEN,1,"Apri progetto");
            popup.getMenu().add(0,SAVE,2,"Salva progetto");
            popup.getMenu().add(0,PDF,3,"Esporta PDF");
            popup.getMenu().add(0,HTML,4,"Esporta HTML");
            popup.setOnMenuItemClickListener(item->{
                int code=item.getItemId();
                if(code==0) confirm("Creare un nuovo progetto?",()->{ doc=new Core(); homeOffset=0; render(); });
                else if(code==OPEN) confirm("Aprire un progetto?",()->pick(OPEN));
                else pick(code);
                return true;
            });
            popup.show();
        });
        footer.removeAllViews();
        footer.setVisibility(page==0?View.GONE:View.VISIBLE);
        if(page!=0) {
            LinearLayout values=flex(footer);
            text(values,"Totale preventivo",12,MUTED,false);
            total=text(values,"",21,TEAL,true);
            detail=text(values,"",13,MUTED,false);
            TextView next=new TextView(this);
            next.setText(page==5?"Stampe  ›":page==6 || page==4?"Esporta PDF":"Avanti  ›");
            next.setTextSize(15);
            next.setTextColor(WHITE);
            next.setGravity(Gravity.CENTER);
            next.setTypeface(Typeface.DEFAULT_BOLD);
            next.setBackground(shape(TEAL,12));
            footer.addView(next,dp(103),dp(48));
            tap(next,()->{ if(page==4 || page==6) pick(PDF); else go(page==5?1:page+1); });
        }
    }
    private void section(int id,String subtitle) {
        LinearLayout row=panel(true);
        row.setMinimumHeight(dp(74));
        row.addView(symbol(id),dp(42),dp(42));
        LinearLayout content=flex(row);
        content.setPadding(dp(12),0,dp(3),0);
        text(content,TITLES[id],17,INK,true);
        text(content,subtitle,14,MUTED,false).setPadding(0,dp(2),0,0);
        row.addView(symbol(7),dp(30),dp(30));
        tap(row,()->go(id));
    }
    private void home() {
        LinearLayout project=panel(true);
        project.setMinimumHeight(dp(102));
        image(project,60,true);
        LinearLayout info=flex(project);
        info.setPadding(dp(13),0,dp(3),0);
        text(info,"PROGETTO",11,TEAL,true).setLetterSpacing(.10f);
        TextView name=text(info,doc.info[0].trim().isEmpty()?"Nuovo progetto":doc.info[0],18,INK,true);
        name.setMaxLines(2);
        name.setEllipsize(TextUtils.TruncateAt.END);
        name.setPadding(0,dp(2),0,dp(2));
        TextView client=text(info,doc.info[1].trim().isEmpty()?"Aggiungi cliente e foto":doc.info[1],14,MUTED,false);
        client.setMaxLines(1);
        client.setEllipsize(TextUtils.TruncateAt.END);
        project.addView(symbol(7),dp(30),dp(30));
        tap(project,()->go(5));
        String material=doc.prints.size()==1?doc.prints.get(0)[1]:doc.prints.size()+" stampe";
        section(1,(material.trim().isEmpty()?"Filamento":material)+"  ·  Peso, durata e ripetizioni");
        section(2,"Energia, ammortamento e scarti");
        int count=doc.extras.size();
        section(3,count==0?"Ore di lavoro e accessori":doc.settings[7]+" h  ·  "+count+(count==1?" accessorio":" accessori"));
        section(4,"Logo aziendale, ricarico e sconto");
        LinearLayout summary=panel(false);
        LinearLayout row=box(summary,true);
        row.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout left=flex(row);
        text(left,"Totale preventivo",16,TEAL,true);
        total=text(left,"",25,INK,true);
        TextView open=new TextView(this);
        open.setText("Dettagli  ›");
        open.setTextColor(TEAL);
        open.setTypeface(Typeface.DEFAULT_BOLD);
        open.setBackground(shape(MINT,10));
        open.setPadding(dp(12),dp(9),dp(12),dp(9));
        row.addView(open);
        tap(summary,()->go(6));
        detail=text(summary,"",14,MUTED,false);
        detail.setPadding(0,dp(4),0,dp(8));
        String[] parts;
        try { parts=doc.summary().split("\n"); } catch(IllegalArgumentException ex) { return; }
        if(parts.length<15) return;
        double margin=parts.length>15 ? Double.parseDouble(value(parts[15]).replace("%","").replace(',','.')) : 0;
        LinearLayout bar=box(summary,true);
        bar.getLayoutParams().height=dp(7);
        bar.setBackground(shape(MINT,4));
        bar.setClipToOutline(true);
        bar.setWeightSum(100);
        View fill=new View(this);
        fill.setBackgroundColor(margin<0?0xffbe5244:0xff59a77d);
        bar.addView(fill,new LinearLayout.LayoutParams(0,-1,(float)Math.min(100,Math.abs(margin))));
        LinearLayout metrics=box(summary,true);
        metrics.setPadding(0,dp(9),0,0);
        for(int i:new int[]{10,14,15}) {
            LinearLayout col=flex(metrics);
            text(col,i==10?"Costi":i==14?"Guadagno":"Margine",12,MUTED,false);
            text(col,i<parts.length?value(parts[i]):"—",14,i!=10 && margin<0?0xffa43e32:INK,true);
        }
    }
    private String value(String line) {
        return line.substring(line.lastIndexOf("    ")+4);
    }
    private void refresh() {
        detail.setTextColor(MUTED);
        try {
            String[] lines=doc.summary().split("\n",3);
            total.setText(lines[0]);
            detail.setText(lines[1]);
        } catch (IllegalArgumentException ex) {
            total.setText("—");
            detail.setText(ex.getMessage());
            detail.setTextColor(0xffa43e32);
        }
    }
    private void render() {
        body.removeAllViews();
        navigation();
        if(page==0) home();
        else if(page==5) {
            LinearLayout c=card("Dati del progetto");
            field(c,"Progetto",doc.info,0,false);
            field(c,"Cliente",doc.info,1,false);
            if (doc.photo.length>0) {
                ImageView img=new ImageView(this);
                img.setImageBitmap(BitmapFactory.decodeByteArray(doc.photo,0,doc.photo.length));
                img.setContentDescription("Foto del progetto");
                c.addView(img,-1,dp(165));
                button(c,"Rimuovi foto",false,()->{ doc.photo=new byte[0]; render(); });
            }
            button(c,doc.photo.length==0 ? "+ Aggiungi foto" : "Cambia foto",true,()->pick(PHOTO));
            label(body,"Bozza salvata sul dispositivo. Usa Salva per creare un file .price3d.",14,INK);
        } else if (page==1) {
            rows(true);
        } else if (page==2) {
            LinearLayout c=card("Energia e stampante");
            String[] labels={"Energia elettrica (€/kWh)","Potenza media (kW)","Acquisto stampante (€)",
                "Vita utile (h)","Manutenzione (€/h)","Scarti e prove (%)"};
            for(int i=0;i<6;i++) {
                if(i==2) c=card("Ammortamento e manutenzione");
                field(c,labels[i],doc.settings,i,true);
                if(i==3) label(c,"Imposta 0 per escludere l’ammortamento.",13,MUTED);
            }
            label(c,"Gli scarti incidono su filamento, energia, ammortamento e manutenzione.",13,MUTED);
        } else if(page==3) {
            LinearLayout c=card("Lavoro manuale");
            field(c,"Ore di lavoro (decimali o h:mm)",doc.settings,7,false);
            field(c,"Tariffa (€/h)",doc.settings,6,true);
            label(c,"Inserisci il tempo di lavoro per l’intero ordine.",13,MUTED);
            rows(false);
        } else if(page==4) {
            LinearLayout c=card("Prezzo di vendita");
            field(c,"Ricarico (%)",doc.settings,8,true);
            field(c,"Sconto (€)",doc.settings,9,true);
            c=card("Logo aziendale");
            if(company.length>0) {
                ImageView img=new ImageView(this);
                img.setImageBitmap(BitmapFactory.decodeByteArray(company,0,company.length));
                img.setContentDescription("Logo aziendale");
                c.addView(img,-1,dp(88));
            }
            label(c,"Usato per tutti i preventivi su questo dispositivo.",13,MUTED);
            button(c,company.length==0?"Importa logo":"Cambia logo",false,()->pick(LOGO));
            if(company.length>0) button(c,"Rimuovi logo",false,()->{
                companyFile.delete();
                if(companyFile.getBaseFile().exists()) { toast("Impossibile rimuovere il logo"); return; }
                company=new byte[0];
                render();
            });
            c=card("Dati del preventivo");
            String[] labels={"Emesso da","Contatti","Data","Numero preventivo","Note e pagamento"};
            for (int i=0;i<labels.length;i++) field(c,labels[i],doc.info,i+2,false);
            button(body,"Dettaglio costi",false,()->go(6));
            button(body,"Esporta HTML",false,()->pick(HTML));
        } else {
            try {
                String[] lines=doc.summary().split("\n");
                LinearLayout c=card("Costi di produzione");
                for(int i=2;i<lines.length;i++) {
                    if(i==11) c=card("Prezzo e margine");
                    LinearLayout row=box(c,true);
                    row.setPadding(0,dp(7),0,dp(7));
                    int split=lines[i].lastIndexOf("    ");
                    if(split<0) continue;
                    text(flex(row),lines[i].substring(0,split),15,MUTED,false);
                    TextView amount=text(flex(row),value(lines[i]),15,INK,true);
                    amount.setGravity(Gravity.END);
                }
            } catch(IllegalArgumentException ex) {
                label(card("Dati da completare"),ex.getMessage(),15,INK);
            }
            button(body,"Modifica preventivo",false,()->go(4));
        }
        if(page==0 || page==4 || page==6) {
            LinearLayout notes=panel(false);
            for(String line:notices) label(notes,line,14,MUTED);
        }
        refresh();
        scroll.requestFocus();
        scroll.post(()->scroll.scrollTo(0,page==0?homeOffset:0));
    }
    private void rows(boolean prints) {
        List<String[]> list=prints ? doc.prints : doc.extras;
        String[] labels=prints ? new String[]{"Descrizione","Filamento","Prezzo (€/kg)","Peso (g)",
            "Durata (decimali o h:mm)","Ripetizioni"} : new String[]{"Accessorio","Quantità","Prezzo unitario (€)"};
        for (int i=0;i<list.size();i++) {
            String[] row=list.get(i);
            LinearLayout c=card((prints ? "Stampa " : "Accessorio ")+(i+1));
            for (int j=0;j<labels.length;j++) field(c,labels[j],row,j,prints ? j>=2 && j!=4 : j>0);
            if (!prints || list.size()>1) button(c,"Rimuovi",false,()->{ list.remove(row); render(); });
        }
        if (list.size()<1000) button(body,prints ? "+ Aggiungi stampa" : "+ Aggiungi accessorio",true,()->{
            list.add(prints ? new Core().prints.get(0) : new String[]{"","1","0"});
            render();
            scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
        });
    }
    private void confirm(String title, Runnable action) {
        new AlertDialog.Builder(this).setTitle(title).setMessage("La bozza corrente verrà sostituita.")
            .setNegativeButton("Annulla",null).setPositiveButton("Continua",(d,w)->action.run()).show();
    }
    private void toast(String message) { Toast.makeText(this,message,Toast.LENGTH_LONG).show(); }
    private void pick(int code) {
        boolean save=code==SAVE || code==HTML || code==PDF;
        if (save) {
            try { doc.summary(); } catch (IllegalArgumentException e) { toast(e.getMessage()); return; }
        }
        Intent intent=new Intent(save ? Intent.ACTION_CREATE_DOCUMENT : Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType(code==PHOTO || code==LOGO ? "image/*" : code==PDF ? "application/pdf" : code==HTML ? "text/html" : save ? "application/octet-stream" : "*/*");
        if (save) intent.putExtra(Intent.EXTRA_TITLE,code==PDF ? "Preventivo.pdf" : code==HTML ? "Preventivo.html" : "Progetto.price3d");
        startActivityForResult(intent,code);
    }
    private byte[] read(Uri uri) throws IOException {
        try (InputStream in=getContentResolver().openInputStream(uri);
             ByteArrayOutputStream bytes=new ByteArrayOutputStream()) {
            if (in==null) throw new IOException("File non disponibile");
            byte[] buf=new byte[16384];
            int n;
            while ((n=in.read(buf))!=-1) {
                if (bytes.size()+n>24*1024*1024) throw new IOException("Il file supera 24 MB");
                bytes.write(buf,0,n);
            }
            return bytes.toByteArray();
        }
    }
    @Override protected void onActivityResult(int code,int result,Intent data) {
        super.onActivityResult(code,result,data);
        if (result!=RESULT_OK || data==null || data.getData()==null) return;
        Uri uri=data.getData();
        Core snapshot=doc;
        getWindow().setFlags(WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE,WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE);
        detail.setText("Elaborazione…");
        IO.execute(()->{
            try {
                if (code==OPEN) {
                    Core loaded=Core.open(read(uri));
                    runOnUiThread(()->{ doc=loaded; homeOffset=0; render(); });
                } else if (code==LOGO) {
                    Core holder=new Core();
                    holder.image(read(uri));
                    FileOutputStream stream=companyFile.startWrite();
                    try {
                        stream.write(holder.photo);
                        companyFile.finishWrite(stream);
                    } catch(IOException e) {
                        companyFile.failWrite(stream);
                        throw e;
                    }
                    runOnUiThread(()->{ company=holder.photo; render(); toast("Logo aziendale salvato"); });
                } else if (code==PHOTO) {
                    snapshot.image(read(uri));
                    runOnUiThread(this::render);
                } else {
                    try (OutputStream out=getContentResolver().openOutputStream(uri,"wt")) {
                        if (out==null) throw new IOException("Destinazione non disponibile");
                        if(code==PDF) QuoteExport.write(snapshot,company,notices,out);
                        else out.write(code==HTML ? QuoteExport.html(snapshot,company,notices) : snapshot.encode(true));
                    }
                    runOnUiThread(()->toast("File salvato"));
                }
            } catch (Exception e) {
                runOnUiThread(()->toast("Operazione non riuscita. "+e.getMessage()));
            } finally {
                runOnUiThread(()->{ getWindow().clearFlags(WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE); refresh(); });
            }
        });
    }
}
