import java.io.ByteArrayOutputStream;
import java.io.FileInputStream;
import java.lang.reflect.Method;

public class ZPerfHelper {
    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            return;
        }
        Class<?> cls = Class.forName("android.util.NubiaPerfConfig");
        if ("unpack".equals(args[0])) {
            Method m = cls.getDeclaredMethod("readPerformaceConfigXml", String.class);
            m.setAccessible(true);
            Object res = m.invoke(null, args[1]);
            if (res != null) {
                System.out.print(res.toString());
            }
        } else if ("pack".equals(args[0]) && args.length >= 3) {
            FileInputStream fis = new FileInputStream(args[1]);
            ByteArrayOutputStream baos = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = fis.read(buf)) != -1) {
                baos.write(buf, 0, n);
            }
            fis.close();
            String xml = new String(baos.toByteArray(), "UTF-8");
            Method m = cls.getDeclaredMethod("nativeEncryptionContent2ConfigXml", String.class, String.class);
            m.setAccessible(true);
            Object res = m.invoke(null, xml, args[2]);
            System.out.println("PACK=" + res);
        }
    }
}
