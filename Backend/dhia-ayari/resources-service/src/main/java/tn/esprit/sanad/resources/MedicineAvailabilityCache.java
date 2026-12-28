package tn.esprit.sanad.resources;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

@Component
public class MedicineAvailabilityCache {
    private static final String REVISION="sanad:resources:availability:revision";
    private final StringRedisTemplate redis;
    private final ObjectMapper json;
    public MedicineAvailabilityCache(StringRedisTemplate redis,ObjectMapper json) {
        this.redis=redis; this.json=json;
    }

    public String revision() {
        try {
            String value=redis.opsForValue().get(REVISION);
            return value==null?"0":value;
        } catch (Exception unavailable) { return null; }
    }

    public List<Map<String,Object>> read(String revision,String query,String zone) {
        if (revision==null) return null;
        try {
            String key=key(revision,query,zone);
            String value=redis.opsForValue().get(key);
            return value==null?null:json.readValue(value,new TypeReference<>() {});
        } catch (Exception unavailable) { return null; }
    }

    public void write(String revision,String query,String zone,List<Map<String,Object>> result) {
        if (revision==null || !revision.equals(revision())) return;
        try {
            redis.opsForValue().set(key(revision,query,zone),json.writeValueAsString(result),Duration.ofSeconds(30));
        } catch (Exception unavailable) { /* PostgreSQL remains authoritative. */ }
    }

    public void invalidateAfterCommit() {
        if (TransactionSynchronizationManager.isActualTransactionActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override public void afterCommit() { invalidate(); }
            });
        } else invalidate();
    }

    private void invalidate() {
        try { redis.opsForValue().increment(REVISION); }
        catch (Exception unavailable) { /* Cache entries expire after 30 seconds. */ }
    }

    private String key(String revision,String query,String zone) {
        return "sanad:resources:availability:"+revision+":"
            +query.length()+":"+query+":"+zone;
    }
}
