import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;

public class DumpXtensaMultiRange extends GhidraScript {
    @Override public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 3 || (args.length - 1) % 2 != 0)
            throw new IllegalArgumentException("output start end [start end ...]");
        try (java.io.PrintWriter out = new java.io.PrintWriter(args[0])) {
            for (int i = 1; i < args.length; i += 2) {
                Address p = toAddr(Long.decode(args[i]));
                Address end = toAddr(Long.decode(args[i + 1]));
                out.printf("# range %s..%s%n", args[i], args[i + 1]);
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
        println("dumped requested ranges");
    }
}
