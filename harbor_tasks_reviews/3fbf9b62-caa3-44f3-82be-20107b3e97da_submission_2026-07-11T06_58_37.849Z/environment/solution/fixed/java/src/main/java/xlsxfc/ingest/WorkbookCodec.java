package xlsxfc.ingest;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
public final class WorkbookCodec {
    public static String encode(String workbookLaneId, int pointCount, double firstMz) {
        try {
            String rel = workbookLaneId + "|" + pointCount + "|" + String.format("%.6f", firstMz);
            byte[] h = MessageDigest.getInstance("SHA-256").digest(rel.getBytes(StandardCharsets.UTF_8));
            int prefix = ((h[0] & 0xFF) << 24) | ((h[1] & 0xFF) << 16) | ((h[2] & 0xFF) << 8) | (h[3] & 0xFF);
            return String.format("%08x:%s", prefix, rel);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }
}
