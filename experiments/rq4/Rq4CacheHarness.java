import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.sql.DriverManager;
import java.util.*;
import java.util.regex.Pattern;
import su.nsk.iae.reflex.ReflexVcg;
import su.nsk.iae.reflex.ann.AnnTranslator.TemporalStyle;
import su.nsk.iae.reflex.incremental.*;
import su.nsk.iae.reflex.inv.Selection;
import su.nsk.iae.reflex.vc.VcWriter;

public class Rq4CacheHarness {
    record Pair(String vc, String part) {}
    record Fixture(Path out, List<VcWriter.Written> written, Map<String, String> expected) {}
    record Measurement(double millis, int calls, int bases, long before, long after,
                       int accepted, int rejected, VerificationGate.Verdict verdict) {}

    static final Pattern BASE = Pattern.compile("(?m)^Building IncBase_\\w+_[a-f0-9]{8}(?: |\\.)");
    static final Pattern INFRA = Pattern.compile(
        "(?im)^\\*{3} (?:Timeout\\b|Undefined session\\b|Bad session\\b|No such file\\b|Out of memory\\b)");
    static Path root, source, baseline;
    static String program, temporal, invariants;
    static long seconds;
    static IsabelleRunner runner;
    static List<Pair> pairs;
    static final List<String> measures = new ArrayList<>();
    static final List<String> controls = new ArrayList<>();

    static void require(boolean condition, String why) {
        if (!condition) throw new IllegalStateException(why);
    }

    static String read(Path path) throws Exception {
        return Files.readString(path, StandardCharsets.UTF_8).replace("\r\n", "\n");
    }

    static ReflexVcg generator(Path input, Path destination) throws Exception {
        Files.createDirectories(destination);
        ReflexVcg vcg = ReflexVcg.load(input);
        require(program.equals(vcg.getProgram().getName()), "Unexpected program in " + input);
        vcg.setTemporalStyle(TemporalStyle.valueOf(temporal.toUpperCase(Locale.ROOT)));
        vcg.setExtraInvariantSelection(Selection.parse(invariants));
        vcg.generate(destination);
        require(vcg.getSmtOutcomes().isEmpty(), "Unexpected SMT outcomes");
        return vcg;
    }

    static Fixture fixture(Path out, ReflexVcg generated) throws Exception {
        Map<String, String> expected = new LinkedHashMap<>();
        for (VcWriter.Written w : generated.getWritten()) {
            expected.put(w.name(), VcFile.skeleton(read(out.resolve(w.name() + ".thy"))));
        }
        return new Fixture(out, generated.getWritten(), expected);
    }

    static Fixture prepare(Path out) throws Exception {
        Fixture clean = fixture(out, generator(source, out));
        for (Pair pair : pairs) {
            Path target = out.resolve(pair.vc() + ".thy");
            VcFile original = VcFile.read(baseline.resolve(pair.vc() + ".thy"));
            VcFile fresh = VcFile.read(target);
            require(original.fingerprint().equals(fresh.fingerprint()), "Baseline fingerprint changed: " + pair);
            VcFile.PartBlock block = original.part(pair.part());
            require(block.hasProof() && !fresh.part(pair.part()).hasProof(), "Unexpected proof seed: " + pair);
            Files.writeString(target, ProofReplay.replaceBlock(read(target), pair.part(), block.proof()));
        }
        return clean;
    }

    static String bytesDigest(Fixture f) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (var files = Files.list(f.out())) {
            for (Path file : files.filter(p -> p.toString().endsWith(".thy")).sorted().toList()) {
                digest.update(file.getFileName().toString().getBytes(StandardCharsets.UTF_8));
                digest.update(Files.readAllBytes(file));
            }
        }
        return HexFormat.of().formatHex(digest.digest());
    }

    static final class CountedKernel implements Kernel {
        final String identity;
        final String run;
        int calls;
        int bases;
        CountedKernel(String identity, String run) {
            this.identity = identity;
            this.run = run;
        }
        public String describe() {
            return identity;
        }
        public Map<String, IsabelleRunner.Result> build(
                Path generated, String program, String purpose, List<IsabelleRunner.Job> jobs, long timeout) {
            require(!jobs.isEmpty(), "An empty build should not be submitted");
            calls++;
            Map<String, IsabelleRunner.Result> results = runner.build(generated, program, purpose, jobs, timeout);
            try {
                Path log = generated.resolve("isabelle-work").resolve(purpose).resolve("build.out");
                String trace = read(log);
                Files.copy(log, root.resolve(run + "-build-" + calls + ".log"));
                require(!INFRA.matcher(trace).find(), "Isabelle infrastructure error, see " + log);
                bases += Math.toIntExact(BASE.matcher(trace).results().count());
            } catch (Exception error) {
                throw new IllegalStateException(error);
            }
            return results;
        }
    }

    static long rows(Path db, String identity) throws Exception {
        try (var connection = DriverManager.getConnection(
                "jdbc:h2:file:" + db.toAbsolutePath() + ";AUTO_SERVER=FALSE", "sa", "");
             var query = connection.prepareStatement("SELECT COUNT(*) FROM kernel_result WHERE isabelle = ?")) {
            query.setString(1, identity);
            try (var result = query.executeQuery()) {
                result.next();
                return result.getLong(1);
            }
        }
    }

    static Measurement check(Fixture f, Path db, String id, String label) throws Exception {
        String digest = bytesDigest(f);
        CountedKernel counted = new CountedKernel(id, label);
        VerificationGate.Verdict verdict;
        long before, after;
        double millis;
        try (Store store = Store.open(db)) {
            before = rows(db, id);
            long runId = store.newRun(program, digest, label);
            long start = System.nanoTime();
            verdict = VerificationGate.check(f.out(), program, f.written(), f.expected(), Map.of(), Map.of(),
                    Optional.of(counted), store, runId, seconds);
            millis = (System.nanoTime() - start) / 1_000_000.0;
            after = rows(db, id);
        }
        require(digest.equals(bytesDigest(f)), "FinalCheck changed a theory: " + label);
        List<VerificationGate.PartStanding> standings =
                verdict.standing().values().stream().flatMap(List::stream).toList();
        long accepted = standings.stream().filter(p -> p.status() == ConditionStatus.Part.ISABELLE).count();
        long rejected = standings.stream().filter(p -> p.status() == ConditionStatus.Part.FAILED).count();
        require(standings.stream().noneMatch(p ->
                p.status() == ConditionStatus.Part.SOLVER || p.status() == ConditionStatus.Part.UNCHECKED),
                "Unexpected status in " + label);
        Files.writeString(root.resolve(label + "-verdict.txt"), verdict.report());
        return new Measurement(millis, counted.calls, counted.bases, before, after,
                (int) accepted, (int) rejected, verdict);
    }

    static String values(Measurement m) {
        return String.format(Locale.ROOT, "%.3f\t%d\t%d\t%d\t%d\t%d\t%d",
                m.millis(), m.calls(), m.bases(), m.before(), m.after(), m.accepted(), m.rejected());
    }

    static void timing(Fixture f, Path db, String mode, int repeat, String digest) throws Exception {
        String label = mode + "-" + repeat;
        require(digest.equals(bytesDigest(f)), "Input drift before " + label);
        Measurement m = check(f, db, runner.describe(), label);
        long numberOfFiles = pairs.stream().map(Pair::vc).distinct().count();
        boolean warm = mode.equals("warm");
        require(m.accepted() == pairs.size() && m.rejected() == 0, "Baseline rejected in " + label);
        require(m.before() == (warm ? numberOfFiles : 0) && m.after() == numberOfFiles,
                "Unexpected kernel cache row count: " + label);
        require(m.calls() == (warm ? 0 : 1) && m.bases() == (mode.equals("cold_with_base") ? 1 : 0),
                "Unexpected Isabelle build or base state: " + label);
        measures.add(String.join("\t", program, mode, Integer.toString(repeat), values(m),
                runner.describe(), digest, root.resolve(label + "-verdict.txt").toString()));
        System.out.println(label + "\t" + values(m));
    }

    static String at(VerificationGate.Verdict verdict, Pair pair) {
        return verdict.standing().get(pair.vc()).stream().filter(p -> p.name().equals(pair.part()))
                .findFirst().orElseThrow().status().name().toLowerCase(Locale.ROOT);
    }

    static void control(String name, String target, Measurement m, String beforeId, String id,
                        long oldEntries, String targetStatus, Integer archived, Integer active, String mutation) {
        controls.add(String.join("\t", program, name, target, "pass", values(m), beforeId, id,
                Long.toString(oldEntries), targetStatus, archived == null ? "" : archived.toString(),
                active == null ? "" : active.toString(), mutation,
                root.resolve(name + "-verdict.txt").toString()));
    }

    static void cacheControls(Fixture f, Path warmDb, String digest) throws Exception {
        String id = runner.describe();
        long entries = rows(warmDb, id);
        require(entries > 0 && digest.equals(bytesDigest(f)), "Control requires warm cache and unchanged theories");
        String newId = id + "-RQ4-key2";
        Measurement renamed = check(f, warmDb, newId, "isabelle_identity_change");
        require(renamed.before() == 0 && renamed.after() == entries && rows(warmDb, id) == entries
                && renamed.calls() == 1 && renamed.bases() == 0 && renamed.accepted() == pairs.size()
                && renamed.rejected() == 0 && digest.equals(bytesDigest(f)), "Changed kernel identity did not rebuild");
        control("isabelle_identity_change", "", renamed, id, newId, entries, "", null, null, "");

        Pair target = pairs.get(0);
        Path file = f.out().resolve(target.vc() + ".thy");
        String original = read(file);
        try {
            Files.writeString(file, ProofReplay.replaceBlock(original, target.part(), "  by (rule TrueI)"));
            Measurement bad = check(f, warmDb, id, "invalid_block_warm");
            require(bad.before() == entries && bad.calls() > 0 && bad.bases() == 0
                    && bad.accepted() == pairs.size() - 1 && bad.rejected() == 1
                    && at(bad.verdict(), target).equals("failed"), "The corrupt part was not independently rejected");
            control("invalid_block_warm", target.vc() + "/" + target.part(), bad, id, id, entries,
                    at(bad.verdict(), target), null, null, "");
        } finally {
            Files.writeString(file, original);
        }
        require(digest.equals(bytesDigest(f)), "Failed to restore the control input");
    }

    static Map<String, String> fingerprints(Fixture fixture) {
        Map<String, String> result = new LinkedHashMap<>();
        fixture.written().forEach(w -> result.put(w.key(), w.fingerprint()));
        return result;
    }

    static int active(Path out) {
        int count = 0;
        for (Pair pair : pairs) {
            Path file = out.resolve(pair.vc() + ".thy");
            VcFile vc = Files.exists(file) ? VcFile.read(file) : null;
            if (vc != null && vc.part(pair.part()) != null && vc.part(pair.part()).hasProof()) count++;
        }
        return count;
    }

    static void rollback(Path mutation, String mutationName) throws Exception {
        Path out = root.resolve("rollback");
        Fixture original = prepare(out);
        require(active(out) == pairs.size(), "Rollback requires accepted blocks in the original fixture");
        ReflexVcg changed = generator(mutation, out);
        List<Path> archive = changed.getProofSummary().archived();
        List<String> evidence = new ArrayList<>();
        for (Pair pair : pairs) {
            String name = pair.vc() + ".thy";
            String expectedProof = VcFile.read(baseline.resolve(name)).part(pair.part()).proof().strip();
            Path witness = archive.stream().filter(p -> p.getFileName().toString().startsWith(name))
                    .filter(p -> {
                        VcFile archived = VcFile.read(p);
                        return archived != null && archived.part(pair.part()) != null
                                && archived.part(pair.part()).proof().strip().equals(expectedProof);
                    }).findFirst().orElseThrow();
            evidence.add(pair.vc() + "\t" + pair.part() + "\t" + witness);
        }
        Files.write(root.resolve("rollback-archive-evidence.tsv"), evidence);
        require(active(out) == 0, "A seeded proof is still active after the archive mutation");
        Fixture restored = fixture(out, generator(source, out));
        require(fingerprints(original).equals(fingerprints(restored)), "Rollback did not restore the original conditions");
        Measurement result = check(restored, root.resolve("rollback-db"), runner.describe(), "rollback_without_archive");
        int active = active(out);
        require(result.accepted() == 0 && result.rejected() == 0 && result.calls() == 0 && active == 0,
                "The rollback selected a proof without explicit archive access");
        require(archive.stream().allMatch(Files::isRegularFile), "Rollback removed archive evidence");
        control("rollback_without_archive", "", result, runner.describe(), runner.describe(), 0,
                "no_active_proof", evidence.size(), active, mutationName);
    }

    public static void main(String[] args) throws Exception {
        root = Path.of(args[0]);
        program = args[1];
        source = Path.of(args[2]);
        baseline = Path.of(args[3]);
        temporal = args[4];
        invariants = args[5];
        seconds = Long.parseLong(args[6]);
        pairs = Files.readAllLines(root.resolve("pairs.tsv")).stream()
                .map(line -> line.split("\t")).map(cols -> new Pair(cols[0], cols[1])).toList();
        runner = IsabelleRunner.locate().orElseThrow();

        Fixture first = prepare(root.resolve("base-a"));
        timing(first, root.resolve("db-base-a"), "cold_with_base", 1, bytesDigest(first));
        Fixture steady = prepare(root.resolve("steady"));
        String digest = bytesDigest(steady);
        timing(steady, root.resolve("db-base-b"), "cold_with_base", 2, digest);
        Path warmDb = null;
        for (int repeat = 1; repeat <= 4; repeat++) {
            warmDb = root.resolve("db-cold-" + repeat);
            timing(steady, warmDb, "cold", repeat, digest);
        }
        for (int repeat = 1; repeat <= 4; repeat++) {
            timing(steady, warmDb, "warm", repeat, digest);
        }
        Files.write(root.resolve("cache.tsv"), measures);
        if (program.equals("Thermopot") || program.equals("Microgrid")) {
            cacheControls(steady, warmDb, digest);
        }
        if (!args[7].isEmpty()) rollback(Path.of(args[7]), args[8]);
        Files.write(root.resolve("controls.tsv"), controls);
    }
}
