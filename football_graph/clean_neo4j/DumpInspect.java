import java.io.*;
import java.nio.file.*;
import org.neo4j.dbms.archive.StandardCompressionFormat;
import org.apache.commons.compress.archivers.tar.TarArchiveInputStream;
class DumpInspect {
  public static void main(String[] args) throws Exception {
    var base = Path.of(new BufferedReader(new InputStreamReader(System.in, java.nio.charset.StandardCharsets.UTF_8)).readLine());
    var restored=base.resolve(".restore_content_check"); var db=org.neo4j.io.layout.Neo4jLayout.of(restored).databaseLayout("neo4j"); for (var name : args) {
      Path archive=base.resolve(name);
      try (var decoded = new BufferedInputStream(StandardCompressionFormat.decompress(() -> Files.newInputStream(archive)))) {
        decoded.mark(1024);
        byte[] header=decoded.readNBytes(540);
        for (int i=0; i<header.length-5; i++) {
          if (new String(header,i,5,java.nio.charset.StandardCharsets.US_ASCII).equals("ustar")) {
            decoded.reset(); decoded.skipNBytes(i-257);
            try(var tar = new TarArchiveInputStream(decoded)) {
              int files=0; long size=0; boolean nodes=false,rels=false,logs=false;
              for(var entry=tar.getNextTarEntry(); entry!=null; entry=tar.getNextTarEntry()) {

                if(entry.isFile()) {
                  files++; size+=entry.getSize();
                  var filename=Path.of(entry.getName()).getFileName().toString();
                  var folder=filename.startsWith("neostore.transaction.db.")||filename.startsWith("checkpoint.")
                             ? db.getTransactionLogsDirectory() : db.databaseDirectory();
                  var target=folder.resolve(entry.getName()).normalize();
                  if(!target.startsWith(folder)) throw new Exception("Invalid archive path");
                  Files.createDirectories(target.getParent()); Files.copy(tar,target);
                }

                nodes|=entry.getName().endsWith("neostore.nodestore.db");
                rels|=entry.getName().endsWith("neostore.relationshipstore.db");
                logs|=entry.getName().contains("neostore.transaction.db");
              }
              if(!nodes||!rels||!logs) throw new Exception("Missing expected database files");
              System.out.println(name+" "+files+" files, "+size+" bytes; node/relationship stores and logs present");
            }
            break;
          }
        }
      }
    }
    var service=new org.neo4j.dbms.api.DatabaseManagementServiceBuilder(restored).build();
    try(var tx=service.database("neo4j").beginTx();
        var result=tx.execute("MATCH (n:VNFootballClean) WITH count(n) AS n,count(n.pagerank) AS scores MATCH (:VNFootballClean)-[r]->(:VNFootballClean) RETURN n,scores,count(r) AS m")) {
      var row=result.next();
      if(!row.equals(java.util.Map.of("n",1130L,"m",13380L,"scores",1130L))) throw new Exception(row.toString());
      System.out.println("Restored and queried archived store: "+row);
    } finally {
      service.shutdown();
    }
  }
}
