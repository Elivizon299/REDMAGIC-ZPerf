package com.zte.performance.mindsync;
import java.util.*;
public class MindSyncManager {
 public static class Trigger {
   public static Map<String,Object> gpGetDispName2ValueList() {
     Map<String,Object> m=new LinkedHashMap<>();
     m.put("cpu_freq_gold",Arrays.asList("384000", "1555200", "not a frequency"));
     m.put("gpu_freq",new int[]{160,342,1200});
     m.put("unrelated", "123456");
     return m;
   }
 }
}
