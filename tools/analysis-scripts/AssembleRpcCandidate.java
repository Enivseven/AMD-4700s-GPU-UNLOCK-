import ghidra.app.plugin.assembler.Assembler;
import ghidra.app.plugin.assembler.Assemblers;
import ghidra.app.plugin.assembler.AssemblySyntaxException;
import ghidra.app.plugin.assembler.AssemblySemanticException;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

/** Assemble, but do not apply, the public RPC stub for a selected SMU hook/return. */
public class AssembleRpcCandidate extends GhidraScript {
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

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 5) {
            throw new IllegalArgumentException(
                "usage: AssembleRpcCandidate.java SOURCE_ASM OUTPUT_TSV HOOK_ADDR RETURN_ADDR HOOK_SECTION");
        }
        Path source = Path.of(args[0]);
        Path output = Path.of(args[1]);
        long hook = Long.decode(args[2]);
        long returnAddr = Long.decode(args[3]);
        String hookSection = args[4];

        Assembler assembler = Assemblers.getAssembler(currentProgram);
        List<Row> rows = new ArrayList<>();
        long pc = 0;
        String section = "";
        for (String raw : Files.readAllLines(source)) {
            String line = raw.split("#", 2)[0].trim();
            if (line.isEmpty()) continue;
            if (line.startsWith(".section")) {
                section = line.split("\\s+")[1].replace(",", "");
                pc = section.equals(hookSection) ? hook : 0x12000;
                continue;
            }
            if (line.startsWith(".")) continue;
            if (line.equals("j 0x1ba76")) line = String.format("j 0x%x", returnAddr);
            Address at = toAddr(pc);
            byte[] encoded = assembler.assembleLine(at, line);
            if (encoded == null || encoded.length == 0) {
                throw new IllegalStateException("assembler returned no bytes at " + at + " for: " + line);
            }
            rows.add(new Row(pc, line, encoded));
            pc += encoded.length;
        }
        StringBuilder text = new StringBuilder("address\tbytes\tinstruction\n");
        HexFormat hex = HexFormat.of();
        for (Row row : rows) {
            text.append(String.format("0x%05x\t%s\t%s\n", row.address,
                hex.formatHex(row.bytes), row.text));
        }
        Files.createDirectories(output.toAbsolutePath().getParent());
        Files.writeString(output, text.toString());
        println("Assembled " + rows.size() + " instructions without patching program memory; output " + output);
    }
}
