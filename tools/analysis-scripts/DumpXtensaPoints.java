import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;

/** Force-decode short indexed-dispatch entries that overlap in Xtensa listings. */
public class DumpXtensaPoints extends GhidraScript {
    @Override public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) throw new IllegalArgumentException("output ADDRESS [ADDRESS ...]");
        try (java.io.PrintWriter out = new java.io.PrintWriter(args[0])) {
            for (int i = 1; i < args.length; i++) {
                Address start = toAddr(Long.decode(args[i]));
                Address end = start.add(12);
                clearListing(start, end);
                out.printf("# entry %08x%n", start.getOffset());
                Address p = start;
                while (p.compareTo(end) < 0 && !monitor.isCancelled()) {
                    Instruction ins = getInstructionAt(p);
                    if (ins == null) {
                        disassemble(p);
                        ins = getInstructionAt(p);
                    }
                    if (ins == null) {
                        out.printf("%08x  <no decode>%n", p.getOffset());
                        p = p.add(2);
                        continue;
                    }
                    out.printf("%08x  %d  %s%n", p.getOffset(), ins.getLength(), ins.toString());
                    p = p.add(ins.getLength());
                }
            }
        }
        println("dumped indexed dispatch entries");
    }
}
