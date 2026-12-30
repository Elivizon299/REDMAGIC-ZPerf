#!/system/bin/sh
MODDIR="${0%/*}"
LOG="$MODDIR/zperf.log"
CACHE_DIR="$MODDIR/cache"
DEX="$MODDIR/bin/zperf_helper.dex"

until [ "$(getprop sys.boot_completed)" = "1" ]; do
    sleep 2
done
sleep 3

exec > "$LOG" 2>&1
echo "[$(date)] ZPerf service start"

ORIG_CFG=""
for p in /data/system/cube/*/gp_disp_name /data/system/cube/gp_disp_name; do
    [ -f "$p" ] && ORIG_CFG="$p" && break
done
[ -z "$ORIG_CFG" ] && { echo "ERROR: gp_disp_name not found"; exit 0; }

mkdir -p "$CACHE_DIR"
READY_CFG="$CACHE_DIR/gp_disp_name_ready"
HASH_FILE="$CACHE_DIR/orig.sha256"
CUR_HASH=$(sha256sum "$ORIG_CFG" | awk '{print $1}')
OLD_HASH=$(cat "$HASH_FILE" 2>/dev/null)

if [ ! -s "$READY_CFG" ] || [ "$CUR_HASH" != "$OLD_HASH" ]; then
    GOLD_MAX=""; PRI_MAX=""; IDX=0
    for pol in /sys/devices/system/cpu/cpufreq/policy*; do
        [ -f "$pol/scaling_available_frequencies" ] || continue
        MAX_KHZ=$(tr ' ' '\n' < "$pol/scaling_available_frequencies" | grep -E '^[0-9]+$' | sort -n | tail -n 1)
        MAX_MHZ=$((MAX_KHZ / 1000))
        [ "$IDX" -eq 0 ] && GOLD_MAX="$MAX_MHZ"
        [ "$IDX" -eq 1 ] && PRI_MAX="$MAX_MHZ"
        IDX=$((IDX + 1))
    done
    GPU_MAX=""
    if [ -f /sys/class/kgsl/kgsl-3d0/gpu_available_frequencies ]; then
        GPU_HZ=$(tr ' ' '\n' < /sys/class/kgsl/kgsl-3d0/gpu_available_frequencies | grep -E '^[0-9]+$' | sort -n | tail -n 1)
        GPU_MAX=$((GPU_HZ / 1000000))
    fi
    echo "Detected HW: Gold=${GOLD_MAX}MHz, Prime=${PRI_MAX}MHz, GPU=${GPU_MAX}MHz"

    cp "$DEX" /data/local/tmp/zperf_helper.dex
    chmod 644 /data/local/tmp/zperf_helper.dex
    ORIG_XML="/data/local/tmp/zperf_orig.xml"
    PATCHED_XML="/data/local/tmp/zperf_patched.xml"

    su -M -g 1000 1000 -c "CLASSPATH=/data/local/tmp/zperf_helper.dex:/system/framework/framework.jar app_process /data/local/tmp ZPerfHelper unpack $ORIG_CFG" > "$ORIG_XML"
    [ ! -s "$ORIG_XML" ] && { echo "ERROR: unpack failed"; exit 0; }

    cp "$ORIG_XML" "$PATCHED_XML"
    if [ -n "$GOLD_MAX" ] && ! grep -q ",${GOLD_MAX})" "$PATCHED_XML"; then
        sed -i -E "s/(cpu_freq_gold\([0-9,]+)\)/\1,${GOLD_MAX})/g; s/(hispeed_freq_gold\([0-9,]+)\)/\1,${GOLD_MAX})/g" "$PATCHED_XML"
    fi
    if [ -n "$PRI_MAX" ] && ! grep -q ",${PRI_MAX})" "$PATCHED_XML"; then
        sed -i -E "s/(cpu_freq_pri\([0-9,]+)\)/\1,${PRI_MAX})/g; s/(hispeed_freq_pri\([0-9,]+)\)/\1,${PRI_MAX})/g" "$PATCHED_XML"
    fi
    if [ -n "$GPU_MAX" ] && ! grep -q ",${GPU_MAX})" "$PATCHED_XML"; then
        sed -i -E "s/(gpu_freq\([0-9,]+)\)/\1,${GPU_MAX})/g" "$PATCHED_XML"
    fi

    chmod 644 "$PATCHED_XML"
    chcon u:object_r:shell_data_file:s0 "$PATCHED_XML"
    TMP_PACK="/data/system/cubeusercfg/zperf_tmp_pack"
    rm -f "$TMP_PACK"

    su -M -g 1000 1000 -c "CLASSPATH=/data/local/tmp/zperf_helper.dex:/system/framework/framework.jar app_process /data/local/tmp ZPerfHelper pack $PATCHED_XML $TMP_PACK"

    if [ -s "$TMP_PACK" ]; then
        cp "$TMP_PACK" "$READY_CFG"
        echo "$CUR_HASH" > "$HASH_FILE"
        echo "Built $READY_CFG successfully!"
    else
        echo "ERROR: pack failed"
    fi
    rm -f "$TMP_PACK" "$ORIG_XML" "$PATCHED_XML" /data/local/tmp/zperf_helper.dex
fi

if [ -s "$READY_CFG" ]; then
    chown system:system "$READY_CFG"
    chmod 644 "$READY_CFG"
    chcon u:object_r:system_data_file:s0 "$READY_CFG"
    if ! mount | grep -q "$ORIG_CFG"; then
        su -M -c "mount --bind $READY_CFG $ORIG_CFG"
        echo "Mounted $READY_CFG -> $ORIG_CFG"
    fi
fi
