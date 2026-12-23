// Export instructions, functions, and SVC instructions from an imported ARM binary.
import java.io.BufferedWriter;
import java.io.FileWriter;
import java.io.IOException;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

public class ExportArmListing extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) throw new IllegalArgumentException("usage: ExportArmListing OUTPUT_PREFIX");
        String prefix = args[0];
        try (BufferedWriter out = new BufferedWriter(new FileWriter(prefix + ".instructions.tsv"))) {
            out.write("address\tlength\tmnemonic_and_operands\n");
            InstructionIterator it = currentProgram.getListing().getInstructions(true);
            while (it.hasNext()) {
                Instruction inst = it.next();
                String row = inst.getAddress() + "\t" + inst.getLength() + "\t" + inst.toString();
                out.write(row.replace('\n', ' ') + "\n");
                if (inst.getMnemonicString().toLowerCase().startsWith("svc")) println("SVC " + row);
            }
        }
        try (BufferedWriter out = new BufferedWriter(new FileWriter(prefix + ".functions.tsv"))) {
            out.write("entry\tname\tbody_bytes\n");
            FunctionIterator it = currentProgram.getFunctionManager().getFunctions(true);
            while (it.hasNext()) {
                Function fn = it.next();
                out.write(fn.getEntryPoint() + "\t" + fn.getName() + "\t" + fn.getBody().getNumAddresses() + "\n");
            }
        }
        println("Exported ARM listings with prefix " + prefix);
    }
}
