import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;

import java.io.PrintWriter;

public class ExportXtensaListing extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) {
            throw new IllegalArgumentException("usage: ExportXtensaListing.java OUTPUT_PREFIX");
        }
        String prefix = args[0];
        try (PrintWriter out = new PrintWriter(prefix + ".instructions.tsv")) {
            out.println("address\tlength\tmnemonic_and_operands");
            for (Instruction instruction : currentProgram.getListing().getInstructions(true)) {
                StringBuilder text = new StringBuilder(instruction.getMnemonicString());
                for (int i = 0; i < instruction.getNumOperands(); i++) {
                    if (i == 0) text.append(" "); else text.append(", ");
                    text.append(instruction.getDefaultOperandRepresentation(i));
                }
                out.printf("%s\t%d\t%s%n", instruction.getAddress(),
                    instruction.getLength(), text.toString());
            }
        }
        try (PrintWriter out = new PrintWriter(prefix + ".functions.tsv")) {
            out.println("entry\tname\tbody_bytes");
            for (Function function : currentProgram.getFunctionManager().getFunctions(true)) {
                out.printf("%s\t%s\t%d%n", function.getEntryPoint(), function.getName(),
                    function.getBody().getNumAddresses());
            }
        }
        println("Exported listings for " + currentProgram.getName());
    }
}
