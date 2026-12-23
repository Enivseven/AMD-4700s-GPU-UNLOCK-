import ghidra.app.plugin.assembler.Assembler;
import ghidra.app.plugin.assembler.Assemblers;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Offline Xtensa assembler. It only emits a TSV and never patches currentProgram. */
public class AssembleXtensaPayload extends GhidraScript {
    private static class Row {
        long address;
        String text;
        byte[] bytes;
        Row(long address, String text, byte[] bytes) {
            this.address = address;
            this.text = text;
            this.bytes = bytes;
        }
    }
    private static class SourceLine {
        String text;
        String label;
        SourceLine(String text, String label) { this.text = text; this.label = label; }
    }

    private String withResolvedLabel(String text, Map<String, Long> labels,
                                     Set<String> labelNames, long pc) {
        Matcher m = Pattern.compile("^(.*?,\\s*)([A-Za-z_][A-Za-z0-9_]*)\\s*$").matcher(text);
        if (m.matches() && labelNames.contains(m.group(2))) {
            // On the first layout pass, target the branch instruction itself.
            // This keeps the placeholder displacement encodable while still
            // measuring the instruction's real size; later passes use labels.
            long target = labels.getOrDefault(m.group(2), pc);
            return m.group(1) + String.format("0x%x", target);
        }
        return text;
    }

    private List<Row> assemble(Assembler assembler, List<SourceLine> lines,
                               long base, Map<String, Long> oldLabels,
                               Map<String, Long> newLabels,
                               Set<String> labelNames) throws Exception {
        List<Row> rows = new ArrayList<>();
        long pc = base;
        for (SourceLine line : lines) {
            if (line.label != null) {
                newLabels.put(line.label, pc);
                continue;
            }
            String text = withResolvedLabel(line.text, oldLabels, labelNames, pc);
            Address at = toAddr(pc);
            byte[] encoded = assembler.assembleLine(at, text);
            if (encoded == null || encoded.length == 0) {
                throw new IllegalStateException("assembler returned no bytes at " + at + " for: " + text);
            }
            rows.add(new Row(pc, text, encoded));
            pc += encoded.length;
        }
        return rows;
    }

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 3) throw new IllegalArgumentException(
            "usage: AssembleXtensaPayload.java SOURCE_ASM OUTPUT_TSV BASE_ADDRESS");
        Path source = Path.of(args[0]);
        Path output = Path.of(args[1]);
        long base = Long.decode(args[2]);
        List<SourceLine> lines = new ArrayList<>();
        for (String raw : Files.readAllLines(source)) {
            String line = raw.split("#", 2)[0].trim();
            if (line.isEmpty() || line.startsWith(".")) continue;
            if (line.endsWith(":")) lines.add(new SourceLine(null, line.substring(0, line.length() - 1)));
            else lines.add(new SourceLine(line, null));
        }

        Assembler assembler = Assemblers.getAssembler(currentProgram);
        Map<String, Long> labels = new HashMap<>();
        Set<String> labelNames = new java.util.HashSet<>();
        for (SourceLine line : lines) if (line.label != null) labelNames.add(line.label);
        List<Row> rows = List.of();
        for (int pass = 0; pass < 8; pass++) {
            Map<String, Long> next = new HashMap<>();
            rows = assemble(assembler, lines, base, labels, next, labelNames);
            if (next.equals(labels)) break;
            labels = next;
            if (pass == 7) throw new IllegalStateException("label/layout did not converge: " + labels);
        }

        StringBuilder text = new StringBuilder("address\tbytes\tinstruction\n");
        HexFormat hex = HexFormat.of();
        for (Row row : rows) text.append(String.format("0x%05x\t%s\t%s\n",
            row.address, hex.formatHex(row.bytes), row.text));
        Files.createDirectories(output.toAbsolutePath().getParent());
        Files.writeString(output, text.toString());
        println("Assembled " + rows.size() + " instructions without patching program memory; labels " + labels);
    }
}
