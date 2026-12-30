import java.lang.reflect.Array;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.Collection;
import java.util.Map;
import java.util.Set;
import java.util.HashSet;
import java.util.Arrays;

/** Read-only probe of the stock frequency-display getter. No setters or Binder transaction numbers. */
public final class StockRangeProbe {
    private static final Set<String> KEYS = new HashSet<String>(Arrays.asList(
        "cpu_freq_big", "cpu_freq_gold", "cpu_freq_li", "cpu_freq_pri", "cpu_freq_ti", "gpu_freq"));
    private static final int MAX_ITEMS = 256;
    private static boolean allowedText(String s) {
        // Only numeric frequency tuples and unit labels. Never export unrelated map values.
        return s.length() <= 128 && s.matches("(?i)[0-9.,()\\[\\]{}:; /+_\\-\\t\\n\\rHzkMG]+") && s.matches("(?s).*\\d.*");
    }
    private static void emit(String key, Object value, int depth, int[] count) {
        if (value == null || depth > 3 || count[0] >= MAX_ITEMS) return;
        if (value instanceof Collection<?>) {
            for (Object item : (Collection<?>)value) emit(key,item,depth+1,count);
        } else if (value.getClass().isArray()) {
            int n = Math.min(Array.getLength(value), MAX_ITEMS);
            for(int i=0;i<n;i++) emit(key,Array.get(value,i),depth+1,count);
        } else if (value instanceof String || value instanceof Number) {
            String s=String.valueOf(value);
            if(allowedText(s)) {
                System.out.println("FREQUENCY_ITEM\t"+key+"\t"+s.replace('\n',' ').replace('\r',' ').replace('\t',' '));
                count[0]++;
            }
        } else {
            System.out.println("UNSUPPORTED_VALUE_TYPE\t"+key+"\t"+value.getClass().getName());
        }
    }
    public static void main(String[] args) {
        try {
            Class<?> trigger=Class.forName("com.zte.performance.mindsync.MindSyncManager$Trigger");
            Method getter=trigger.getMethod("gpGetDispName2ValueList");
            Object result=getter.invoke(null);
            if(!(result instanceof Map<?,?>)) { System.out.println("READ_DENIED_OR_NO_MAP"); System.exit(2); }
            int matched=0,items=0;
            for(Map.Entry<?,?> e:((Map<?,?>)result).entrySet()) {
                if(!(e.getKey() instanceof String)||!KEYS.contains(e.getKey())) continue;
                String key=(String)e.getKey(); matched++;
                int[] count={0};emit(key,e.getValue(),0,count);items+=count[0];
            }
            System.out.println("MATCHED_KEYS="+matched+" FREQUENCY_ITEMS="+items);
            System.exit(items>0?0:3);
        } catch(InvocationTargetException e) {
            Throwable cause=e.getCause();System.out.println("GETTER_FAILED="+(cause==null?e.getClass().getName():cause.getClass().getName()));System.exit(4);
        } catch(ReflectiveOperationException | SecurityException e) {
            System.out.println("GETTER_UNAVAILABLE="+e.getClass().getName());System.exit(5);
        }
    }
}
