package it.price3d;

import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Core {
    static { System.loadLibrary("price3d"); }
    private static native byte[] run(int action, byte[] input);
    final String[] info, settings;
    final List<String[]> prints = new ArrayList<>(), extras = new ArrayList<>();
    byte[] photo;
    private int cursor;

    Core() { this(run(0, new byte[0])); }
    static Core open(byte[] data) { return new Core(run(1, data)); }
    void image(byte[] data) { photo = run(2, data); }
    String summary() { return new String(run(3, encode(false)), UTF_8); }
    String[] amounts() { return new String(run(5, encode(false)), UTF_8).split("\n"); }
    byte[] html() { return run(4, encode(true)); }

    // Only read Rust-normalized projects or our own private draft (possibly incomplete).
    Core(byte[] data) {
        if (!line(data).equals("Price3D/3")) throw new IllegalArgumentException("Formato errato");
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
        return new String(data, start, cursor++ - start, UTF_8);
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
