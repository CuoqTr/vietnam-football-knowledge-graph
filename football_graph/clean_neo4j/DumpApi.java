import java.nio.file.Path;
import org.neo4j.dbms.api.DatabaseManagementServiceBuilder;
import org.neo4j.dbms.archive.Dumper;
import org.neo4j.dbms.archive.Loader;
import org.neo4j.dbms.archive.StandardCompressionFormat;
import org.neo4j.io.fs.DefaultFileSystemAbstraction;
import org.neo4j.io.layout.Neo4jLayout;

class DumpApi {
    public static void main(String[] args) throws Exception {
        var base = Path.of(new java.io.BufferedReader(new java.io.InputStreamReader(System.in, java.nio.charset.StandardCharsets.UTF_8)).readLine()); var source = Neo4jLayout.of(base.resolve("neo4j_home")).databaseLayout("neo4j");
        var archive = base.resolve("neo4j_verified.dump");
        var restored = base.resolve(".restore_check");
        var target = Neo4jLayout.of(restored).databaseLayout("neo4j");
        try (var fs = new DefaultFileSystemAbstraction()) {
            var dumper = new Dumper(fs);
            java.util.function.Predicate<Path> excluded = p -> p.getFileName().toString().endsWith("_lock");
            dumper.visitPath(source.databaseDirectory(), excluded);
            dumper.visitPath(source.getTransactionLogsDirectory(), excluded);
            try (var output = java.nio.file.Files.newOutputStream(archive, java.nio.file.StandardOpenOption.CREATE_NEW)) {
                dumper.dump(output, StandardCompressionFormat.selectCompressionFormat());
            }
        }
    }
}