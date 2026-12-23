import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;

public class DumpXtensaRange extends GhidraScript {
    @Override public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 3) throw new IllegalArgumentException("output start end");
        Address start = toAddr(Long.decode(args[1]));
        Address end = toAddr(Long.decode(args[2]));
        try (java.io.PrintWriter out = new java.io.PrintWriter(args[0])) {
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
        println("dumped requested range");
    }
}
