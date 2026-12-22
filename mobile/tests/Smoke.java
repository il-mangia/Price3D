package it.price3d;
import java.nio.file.*;
import java.util.Arrays;
import static java.nio.charset.StandardCharsets.UTF_8;

public class Smoke {
    public static void main(String[] args) throws Exception {
        Core d = new Core();
        d.info[0] = "Caffè <3 🧊";
        d.prints.get(0)[3] = "55";
        d.prints.get(0)[4] = "2:00";
        d.settings[7] = "0,1";
        d.settings[9] = "0,25";
        if (!d.summary().startsWith("9,26 €\n")) throw new AssertionError(d.summary());
        if (!Arrays.equals(d.amounts(),new String[]{"9,51 €","-0,25 €","9,26 €"}))
            throw new AssertionError(Arrays.toString(d.amounts()));
        d.image(Files.readAllBytes(Paths.get("../desktop/assets/Logo.png")));
        d.extras.add(new String[]{"Viti", "2", "0,5"});
        Core copy = Core.open(d.encode(true));
        String html = new String(copy.html(), UTF_8);
        for (String term : Arrays.asList("Caffè &lt;3 🧊", "11,26 €", "data:image/png;base64,", "Viti"))
            if (!html.contains(term)) throw new AssertionError(term);
        copy.prints.get(0)[4] = "2:61";
        try { copy.summary(); throw new AssertionError(); }
        catch (IllegalArgumentException expected) { System.out.println("JNI OK"); }
    }
}
