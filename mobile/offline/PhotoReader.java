package it.price3d;

import android.graphics.*;
import android.media.ExifInterface;
import java.io.*;

final class PhotoReader {
    static byte[] png(byte[] data) {
        BitmapFactory.Options o=new BitmapFactory.Options();
        o.inJustDecodeBounds=true;
        BitmapFactory.decodeByteArray(data,0,data.length,o);
        int side=Math.max(o.outWidth,o.outHeight);
        if(o.outWidth<=0 || o.outHeight<=0 || (long)o.outWidth*o.outHeight>40000000)
            throw new IllegalArgumentException("Immagine non valida o troppo grande");
        o.inJustDecodeBounds=false;
        o.inSampleSize=1;
        while(side/o.inSampleSize>=2400) o.inSampleSize*=2;
        Bitmap b=BitmapFactory.decodeByteArray(data,0,data.length,o);
        if(b==null) throw new IllegalArgumentException("Immagine danneggiata");
        float scale=Math.min(1f,1600f/Math.max(b.getWidth(),b.getHeight()));
        Matrix m=new Matrix();
        m.setScale(scale,scale);
        try {
            ExifInterface exif=new ExifInterface(new ByteArrayInputStream(data));
            int orientation=exif.getAttributeInt(ExifInterface.TAG_ORIENTATION,1);
            if(orientation==2 || orientation==5 || orientation==7 || orientation==4) m.postScale(-1,1);
            if(orientation==3 || orientation==4) m.postRotate(180);
            if(orientation==6 || orientation==7) m.postRotate(90);
            if(orientation==5 || orientation==8) m.postRotate(-90);
        } catch(IOException ignored) {}
        Bitmap resized=Bitmap.createBitmap(b,0,0,b.getWidth(),b.getHeight(),m,true);
        if(resized!=b) b.recycle();
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        if(!resized.compress(Bitmap.CompressFormat.PNG,100,out)) throw new IllegalArgumentException("Conversione foto fallita");
        resized.recycle();
        return out.toByteArray();
    }
}
