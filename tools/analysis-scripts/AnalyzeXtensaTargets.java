import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;

import java.io.PrintWriter;

/** Define known firmware-queue handler entry points that auto-analysis missed. */
public class AnalyzeXtensaTargets extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            throw new IllegalArgumentException(
                "usage: AnalyzeXtensaTargets.java OUTPUT_PREFIX ADDRESS [ADDRESS ...]");
        }
        String prefix = args[0];
        Address[] starts = new Address[args.length - 1];
        for (int i = 1; i < args.length; i++) {
            starts[i - 1] = toAddr(Long.decode(args[i]));
            disassemble(starts[i - 1]);
            Function f = getFunctionAt(starts[i - 1]);
            if (f == null) {
                f = createFunction(starts[i - 1], "queue_handler_" + args[i]);
            }
            if (f == null) {
                println("Could not define function at " + starts[i - 1]);
            }
        }
        try (PrintWriter out = new PrintWriter(prefix + ".instructions.tsv")) {
            out.println("address\tlength\tmnemonic_and_operands");
            for (Instruction instruction : currentProgram.getListing().getInstructions(true)) {
                Address a = instruction.getAddress();
                boolean include = false;
                for (Address start : starts) {
                    Function f = getFunctionAt(start);
                    if (f != null && f.getBody().contains(a)) {
                        include = true;
                        break;
                    }
                }
                if (!include) continue;
                StringBuilder text = new StringBuilder(instruction.getMnemonicString());
                for (int i = 0; i < instruction.getNumOperands(); i++) {
                    if (i == 0) text.append(" "); else text.append(", ");
                    text.append(instruction.getDefaultOperandRepresentation(i));
                }
                out.printf("%s\t%d\t%s%n", a, instruction.getLength(), text.toString());
            }
        }
        try (PrintWriter out = new PrintWriter(prefix + ".functions.tsv")) {
            out.println("entry\tname\tbody_bytes");
            for (Address start : starts) {
                Function f = getFunctionAt(start);
                if (f != null) {
                    out.printf("%s\t%s\t%d%n", f.getEntryPoint(), f.getName(),
                        f.getBody().getNumAddresses());
                }
            }
        }
        println("Defined and exported " + starts.length + " Xtensa handler targets");
    }
}
