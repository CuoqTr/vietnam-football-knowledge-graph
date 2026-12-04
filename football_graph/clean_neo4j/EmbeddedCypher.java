import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.neo4j.dbms.api.DatabaseManagementServiceBuilder;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.Map;

class EmbeddedCypher {
    public static void main(String[] args) throws Exception {
        var json = new ObjectMapper();
        var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        var output = new PrintWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8), true);
        var config = json.readTree(input.readLine());
        var service = new DatabaseManagementServiceBuilder(Path.of(config.get("store").asText())).build();
        try {
            var db = service.database(config.get("database").asText());
            for (String line; (line = input.readLine()) != null;) {
                try (var tx = db.beginTx()) {
                    var request = json.readTree(line);
                    var params = json.convertValue(request.get("parameters"), new TypeReference<Map<String, Object>>() {});
                    var rows = new java.util.ArrayList<Map<String, Object>>();
                    try (var result = tx.execute(request.get("query").asText(), params)) {
                        result.forEachRemaining(rows::add);
                    }
                    tx.commit();
                    output.println(json.writeValueAsString(Map.of("records", rows)));
                } catch (Exception exception) {
                    output.println(json.writeValueAsString(Map.of("error", exception.toString())));
                }
            }
        } finally {
            service.shutdown();
        }
    }
}
