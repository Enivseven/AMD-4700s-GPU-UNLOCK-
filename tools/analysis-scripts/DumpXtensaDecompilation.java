import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;

public class DumpXtensaDecompilation extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) throw new IllegalArgumentException("usage: DumpXtensaDecompilation.java OUTPUT_FILE ADDRESS...");
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        try (PrintWriter out = new PrintWriter(args[0])) {
            for (int i = 1; i < args.length; i++) {
                long offset = Long.decode(args[i]);
                Function function = currentProgram.getFunctionManager().getFunctionAt(toAddr(offset));
                out.println("/* requested address " + args[i] + " */");
                if (function == null) {
                    out.println("/* no function entry found */\n");
                    continue;
                }
                DecompileResults result = decomp.decompileFunction(function, 60, monitor);
                out.println("/* entry=" + function.getEntryPoint() + " name=" + function.getName() +
                    " bytes=" + function.getBody().getNumAddresses() + " completed=" + result.decompileCompleted() + " */");
                if (result.getErrorMessage() != null && !result.getErrorMessage().isEmpty())
                    out.println("/* decompiler: " + result.getErrorMessage() + " */");
                if (result.getDecompiledFunction() != null) out.println(result.getDecompiledFunction().getC());
                out.println();
            }
        } finally {
            decomp.dispose();
        }
    }
}
